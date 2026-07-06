"""FastAPI 应用主入口"""
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from app.core.config import settings
from app.database import init_db
from app.api import auth, chat, knowledge
from loguru import logger
import sys

# 配置 Loguru 日志
logger.remove()
logger.add(
    sys.stdout,
    format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
    level="INFO",
)
logger.add(
    "logs/rag_system_{time:YYYY-MM-DD}.log",
    rotation="00:00",
    retention="30 days",
    encoding="utf-8",
    level="DEBUG",
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    logger.info(f"🚀 {settings.APP_NAME} v{settings.APP_VERSION} 启动中...")
    # 初始化数据库
    init_db()
    logger.info("✅ 数据库初始化完成")
    logger.info(f"✅ LLM 模型: {settings.LLM_MODEL}")
    logger.info(f"✅ Embedding 模型: {settings.EMBEDDING_MODEL}")
    if "change-in-production" in settings.SECRET_KEY:
        logger.warning("⚠️ 使用默认 SECRET_KEY，生产环境请务必修改！")
    yield
    logger.info("👋 应用关闭")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="基于 LangChain + 阿里云百炼的 RAG 企业级知识库问答系统",
    lifespan=lifespan,
)

# CORS 配置（开发环境允许前端跨域）
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 限流中间件
from app.utils.rate_limit import rate_limit_middleware
app.middleware("http")(rate_limit_middleware)

# 注册路由
app.include_router(auth.router)
app.include_router(chat.router)
app.include_router(knowledge.router)


@app.get("/", tags=["系统"])
def root():
    """系统根路径"""
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running",
        "docs": "/docs",
    }


@app.get("/health", tags=["系统"])
def health_check():
    """健康检查"""
    return {"status": "healthy"}


@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """全局异常处理 — 正确处理 HTTPException，日志记录其他异常"""
    if isinstance(exc, HTTPException):
        # 直接返回 HTTPException 对应的响应，不 re-raise
        # re-raise 会导致 Starlette ServerErrorMiddleware 崩溃并返回 500
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.detail},
            headers=getattr(exc, "headers", None),
        )
    logger.error(f"未捕获的异常: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": "服务器内部错误，请稍后重试"},
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
        log_level="info",
    )
