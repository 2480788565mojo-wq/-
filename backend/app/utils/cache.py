"""Redis 缓存层 - 企业级性能优化

提供：
- 问答结果缓存（相同问题短时间内直接返回）
- 会话列表缓存
- 知识库统计缓存
"""
import json
import hashlib
from typing import Optional, Any
import redis
from app.core.config import settings
from loguru import logger

# 尝试连接 Redis，失败则降级为内存缓存
try:
    redis_client = redis.from_url(settings.REDIS_URL, decode_responses=True)
    redis_client.ping()
    logger.info("✅ Redis 缓存已连接")
    _redis_available = True
except Exception:
    redis_client = None
    _redis_available = False
    logger.warning("⚠️ Redis 未连接，使用内存缓存降级")

# 简易内存缓存（Redis 不可用时的降级方案）
_memory_cache: dict = {}
_memory_ttl: dict = {}


def _get_cache_key(prefix: str, *args) -> str:
    """生成缓存 Key"""
    raw = f"{prefix}:" + ":".join(str(a) for a in args)
    return f"rag:{prefix}:{hashlib.md5(raw.encode()).hexdigest()[:16]}"


def cache_get(key: str) -> Optional[Any]:
    """从缓存获取值"""
    if _redis_available:
        try:
            data = redis_client.get(key)
            return json.loads(data) if data else None
        except Exception:
            return None
    else:
        import time
        if key in _memory_cache:
            expire_at = _memory_ttl.get(key, 0)
            if expire_at > time.time():
                return _memory_cache[key]
            else:
                del _memory_cache[key]
                del _memory_ttl[key]
    return None


def cache_set(key: str, value: Any, ttl: int = 300):
    """设置缓存（默认5分钟过期）"""
    if _redis_available:
        try:
            redis_client.setex(key, ttl, json.dumps(value, ensure_ascii=False))
        except Exception:
            pass
    else:
        import time
        _memory_cache[key] = value
        _memory_ttl[key] = time.time() + ttl


def cache_delete(pattern: str):
    """删除匹配模式的缓存"""
    if _redis_available:
        try:
            keys = redis_client.keys(pattern)
            if keys:
                redis_client.delete(*keys)
        except Exception:
            pass
    else:
        to_delete = [k for k in _memory_cache if pattern.replace("*", "") in k]
        for k in to_delete:
            _memory_cache.pop(k, None)
            _memory_ttl.pop(k, None)


def cache_qa_result(question: str, answer: str, citations: list):
    """缓存问答结果"""
    key = _get_cache_key("qa", question.lower().strip())
    cache_set(key, {"answer": answer, "citations": citations}, ttl=600)


def get_cached_qa(question: str) -> Optional[dict]:
    """获取缓存的问答结果"""
    key = _get_cache_key("qa", question.lower().strip())
    return cache_get(key)
