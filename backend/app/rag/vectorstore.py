"""ChromaDB 向量存储管理 — 支持 MMR 去重检索"""
from typing import List, Optional, Dict, Any, Tuple
from langchain_chroma import Chroma
from langchain_core.documents import Document
from app.core.config import settings
from app.rag.embeddings import get_embeddings
from loguru import logger

# 全局 Chroma 实例缓存
_vectorstore: Optional[Chroma] = None


def get_vectorstore() -> Chroma:
    """获取或创建 Chroma 向量存储实例（延迟初始化，容错降级）"""
    global _vectorstore
    if _vectorstore is None:
        try:
            embeddings = get_embeddings()
            _vectorstore = Chroma(
                collection_name=settings.CHROMA_COLLECTION_NAME,
                embedding_function=embeddings,
                persist_directory=settings.CHROMA_PERSIST_DIR,
            )
            logger.info("ChromaDB 向量存储初始化成功")
        except Exception as e:
            logger.error(f"ChromaDB 初始化失败: {e}")
            _vectorstore = _FallbackVectorStore()
    return _vectorstore


def reset_vectorstore():
    """重置向量存储缓存（文档变更后调用）"""
    global _vectorstore
    _vectorstore = None


def add_documents_to_vectorstore(documents: List[Document]) -> List[str]:
    """批量添加文档到向量存储，返回文档ID列表"""
    vectorstore = get_vectorstore()
    if isinstance(vectorstore, _FallbackVectorStore):
        logger.warning("ChromaDB 不可用，跳过向量存储")
        return []
    ids = vectorstore.add_documents(documents)
    return ids


def delete_documents_from_vectorstore(ids: List[str]):
    """从向量存储中删除指定文档"""
    if not ids:
        return
    vectorstore = get_vectorstore()
    if isinstance(vectorstore, _FallbackVectorStore):
        return
    vectorstore.delete(ids=ids)


def search_similar(
    query: str,
    top_k: int = None,
    filter_dict: Optional[Dict[str, Any]] = None,
    return_with_scores: bool = False,
):
    """相似度检索

    ChromaDB 返回 L2 距离值（越小越相似），这里自动归一化为 [0,1] 相似度。
    公式: similarity = 1/(1+distance)
      - distance=0 → similarity=1.0（完全相同）
      - distance=1 → similarity=0.5
      - distance=2 → similarity=0.33

    Args:
        query: 查询文本
        top_k: 返回数量
        filter_dict: 元数据过滤
        return_with_scores: 是否返回 (Document, score) 元组列表
    """
    if top_k is None:
        top_k = settings.RETRIEVAL_TOP_K

    vectorstore = get_vectorstore()
    if isinstance(vectorstore, _FallbackVectorStore):
        return [] if return_with_scores else []

    results = vectorstore.similarity_search_with_score(
        query, k=top_k, filter=filter_dict
    )

    # 归一化 L2 距离 → [0,1] 相似度，过滤低相似度结果
    filtered = []
    for doc, distance in results:
        similarity = 1.0 / (1.0 + distance)
        doc.metadata["score"] = round(float(similarity), 4)
        if similarity >= settings.SIMILARITY_THRESHOLD:
            filtered.append((doc, similarity))

    if return_with_scores:
        return filtered
    return [doc for doc, _ in filtered]


def search_mmr(
    query: str,
    top_k: int = None,
    fetch_k: int = None,
    lambda_mult: float = None,
):
    """MMR (Maximum Marginal Relevance) 检索

    在相关性和多样性之间平衡，避免返回冗余结果

    Args:
        query: 查询文本
        top_k: 最终返回数量
        fetch_k: 候选池大小
        lambda_mult: 0~1，越大越偏向相关性（默认 0.7）
    """
    if top_k is None:
        top_k = settings.RETRIEVAL_TOP_K
    if fetch_k is None:
        fetch_k = settings.RETRIEVAL_FETCH_K
    if lambda_mult is None:
        lambda_mult = settings.MMR_LAMBDA

    vectorstore = get_vectorstore()
    if isinstance(vectorstore, _FallbackVectorStore):
        return []

    try:
        results = vectorstore.max_marginal_relevance_search(
            query, k=top_k, fetch_k=fetch_k, lambda_mult=lambda_mult
        )
        # 附加分数信息
        for doc in results:
            if "score" not in doc.metadata:
                doc.metadata["score"] = 0.5
        logger.debug(f"MMR 检索: {len(results)} 条结果 (fetch_k={fetch_k})")
        return results
    except Exception as e:
        logger.warning(f"MMR 检索失败，回退到普通检索: {e}")
        return search_similar(query, top_k=top_k)


def get_retriever(top_k: int = None):
    """获取 LangChain Retriever 接口"""
    if top_k is None:
        top_k = settings.RETRIEVAL_TOP_K
    vectorstore = get_vectorstore()
    if isinstance(vectorstore, _FallbackVectorStore):
        return _FallbackRetriever()
    return vectorstore.as_retriever(
        search_type="similarity",
        search_kwargs={"k": top_k},
    )


class _FallbackVectorStore:
    """ChromaDB 不可用时的降级实现，返回友好提示"""

    def add_documents(self, documents):
        return []

    def delete(self, ids=None, **kwargs):
        pass

    def similarity_search_with_score(self, query, k=5, filter=None):
        return []

    def max_marginal_relevance_search(self, query, k=5, fetch_k=20, lambda_mult=0.7):
        return []

    def as_retriever(self, **kwargs):
        return _FallbackRetriever()


class _FallbackRetriever:
    """降级检索器"""

    def invoke(self, query, **kwargs):
        return []

    def get_relevant_documents(self, query):
        return []
