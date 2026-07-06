"""阿里云百炼 Embedding 模型封装"""
from langchain_community.embeddings import DashScopeEmbeddings
from app.core.config import settings


def get_embeddings() -> DashScopeEmbeddings:
    """获取阿里云百炼 Embedding 实例"""
    return DashScopeEmbeddings(
        model=settings.EMBEDDING_MODEL,
        dashscope_api_key=settings.DASHSCOPE_API_KEY,
    )
