"""应用配置 - 使用 pydantic-settings 管理环境变量"""
from pydantic_settings import BaseSettings
from typing import Optional
import os


class Settings(BaseSettings):
    """应用配置"""
    # 应用基础
    APP_NAME: str = "RAG知识库问答系统"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True
    SECRET_KEY: str = "your-secret-key-change-in-production-please"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440  # 24 hours

    # 数据库
    DATABASE_URL: str = "sqlite:///./rag_system.db"

    # 阿里云百炼 DashScope
    DASHSCOPE_API_KEY: str = ""
    LLM_MODEL: str = "qwen-plus"  # qwen-turbo / qwen-plus / qwen-max
    EMBEDDING_MODEL: str = "text-embedding-v2"

    # ChromaDB 向量数据库
    CHROMA_PERSIST_DIR: str = "./chroma_db"
    CHROMA_COLLECTION_NAME: str = "knowledge_base"

    # Redis (可选，用于缓存和 Celery)
    REDIS_URL: str = "redis://localhost:6379/0"

    # 文档处理
    UPLOAD_DIR: str = "./uploads"
    MAX_UPLOAD_SIZE_MB: int = 50
    CHUNK_SIZE: int = 500
    CHUNK_OVERLAP: int = 50

    # RAG 检索
    RETRIEVAL_TOP_K: int = 5
    RETRIEVAL_FETCH_K: int = 10  # 混合检索候选数
    SIMILARITY_THRESHOLD: float = 0.7
    VECTOR_WEIGHT: float = 0.7  # 混合检索中向量权重
    BM25_WEIGHT: float = 0.3  # 混合检索中 BM25 权重
    MMR_LAMBDA: float = 0.7  # MMR 去重: 相关性 vs 多样性
    RRF_K: int = 60  # RRF 融合参数
    RERANK_ENABLED: bool = False  # 是否启用 Rerank（需额外 API）
    QUERY_REWRITE_ENABLED: bool = True  # 是否启用追问改写

    # 管理员默认账户
    ADMIN_USERNAME: str = "admin"
    ADMIN_PASSWORD: str = "123456"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()

# 确保上传目录存在
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
os.makedirs(settings.CHROMA_PERSIST_DIR, exist_ok=True)
