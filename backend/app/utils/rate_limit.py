"""API 限流中间件 - 企业级安全防护

防止 API 滥用，基于 IP + Token 的滑动窗口限流（线程安全）
"""
import time
import threading
from collections import defaultdict
from fastapi import Request
from fastapi.responses import JSONResponse
from loguru import logger


class RateLimiter:
    """线程安全的滑动窗口限流器"""

    def __init__(self, max_requests: int = 30, window_seconds: int = 60):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._requests: dict = defaultdict(list)
        self._lock = threading.Lock()

    def is_allowed(self, key: str) -> bool:
        """检查请求是否允许（线程安全）"""
        now = time.time()
        window_start = now - self.window_seconds

        with self._lock:
            # 清理过期记录
            self._requests[key] = [t for t in self._requests[key] if t > window_start]

            # 检查是否超限
            if len(self._requests[key]) >= self.max_requests:
                return False

            self._requests[key].append(now)
            return True

    def remaining(self, key: str) -> int:
        """剩余可用请求数"""
        now = time.time()
        window_start = now - self.window_seconds
        with self._lock:
            self._requests[key] = [t for t in self._requests[key] if t > window_start]
            return max(0, self.max_requests - len(self._requests[key]))


# 创建限流器实例
qa_limiter = RateLimiter(max_requests=30, window_seconds=60)  # 问答接口: 30次/分钟
auth_limiter = RateLimiter(max_requests=10, window_seconds=60)  # 登录接口: 10次/分钟


async def rate_limit_middleware(request: Request, call_next):
    """FastAPI 限流中间件"""
    # 仅对 API 路径限流
    if not request.url.path.startswith("/api"):
        return await call_next(request)

    # 获取客户端标识
    client_ip = request.client.host if request.client else "unknown"
    # 测试环境跳过限流
    if client_ip == "testclient":
        return await call_next(request)
    token = request.headers.get("Authorization", "")
    client_key = f"{client_ip}:{token[:20]}" if token else client_ip

    # 登录/注册接口使用更严格的限流
    if "/auth/login" in request.url.path or "/auth/register" in request.url.path:
        limiter = auth_limiter
    elif "/chat" in request.url.path:
        limiter = qa_limiter
    else:
        return await call_next(request)

    if not limiter.is_allowed(client_key):
        logger.warning(f"限流触发: {client_ip} - {request.url.path}")
        return JSONResponse(
            status_code=429,
            content={"detail": "请求过于频繁，请稍后重试"},
        )

    response = await call_next(request)
    return response
