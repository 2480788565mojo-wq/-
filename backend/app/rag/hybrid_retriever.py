"""混合检索编排器 — BM25 + 向量检索 + RRF 融合 + MMR 去重"""
from typing import List, Tuple
from langchain_core.documents import Document
from app.core.config import settings
from app.rag.vectorstore import search_similar, search_mmr
from app.rag.bm25_index import get_bm25_index
from loguru import logger


def _rrf_fusion(
    vector_results: List[Tuple[Document, float]],
    bm25_results: List[Tuple[Document, float]],
    k: int = 60,
    vector_weight: float = 0.7,
    bm25_weight: float = 0.3,
) -> List[Document]:
    """Reciprocal Rank Fusion — 融合两个排序列表

    RRF score = Σ w_i / (k + rank_i)
    不需要归一化分数，天然适合不同尺度的检索器融合
    """
    doc_scores: dict = {}
    doc_map: dict = {}  # id -> Document

    # 向量检索结果
    for rank, (doc, score) in enumerate(vector_results):
        doc_id = doc.metadata.get("chunk_id", id(doc))
        doc_scores[doc_id] = doc_scores.get(doc_id, 0) + vector_weight / (k + rank + 1)
        doc_map[doc_id] = doc

    # BM25 检索结果
    for rank, (doc, score) in enumerate(bm25_results):
        doc_id = doc.metadata.get("chunk_id", id(doc))
        doc_scores[doc_id] = doc_scores.get(doc_id, 0) + bm25_weight / (k + rank + 1)
        doc_map[doc_id] = doc

    # 按 RRF 分数降序排序
    sorted_ids = sorted(doc_scores, key=doc_scores.get, reverse=True)
    return [doc_map[did] for did in sorted_ids]


def hybrid_search(
    query: str,
    top_k: int = None,
    vector_weight: float = 0.7,
    bm25_weight: float = 0.3,
) -> List[Document]:
    """混合检索入口

    1. 向量检索 (ChromaDB) → 2×top_k 候选
    2. BM25 关键词检索 → 2×top_k 候选
    3. RRF 融合 → 2×top_k 候选
    4. MMR 去重 → top_k 结果
    """
    if top_k is None:
        top_k = settings.RETRIEVAL_TOP_K

    fetch_k = top_k * 2  # 多拿一些候选用于融合和去重

    # 1. 向量检索（拿更多候选）
    vector_results = search_similar(query, top_k=fetch_k, return_with_scores=True)

    # 2. BM25 检索
    bm25 = get_bm25_index()
    bm25_results = bm25.search(query, top_k=fetch_k)

    logger.debug(f"混合检索: 向量={len(vector_results)}, BM25={len(bm25_results)}")

    # 3. RRF 融合
    if vector_results and bm25_results:
        fused = _rrf_fusion(vector_results, bm25_results, k=60,
                           vector_weight=vector_weight, bm25_weight=bm25_weight)
    elif vector_results:
        fused = [d for d, _ in vector_results]
    elif bm25_results:
        fused = [d for d, _ in bm25_results]
    else:
        return []

    # 4. MMR 去重精选
    final_results = _mmr_select(query, fused, top_k)

    logger.info(f"混合检索完成: {len(final_results)} 条结果")
    return final_results


def _mmr_select(
    query: str,
    candidates: List[Document],
    top_k: int,
    lambda_param: float = 0.7,
) -> List[Document]:
    """Maximum Marginal Relevance — 多样性与相关性平衡

    MMR = λ·relevance(q, d) - (1-λ)·max_similarity(d, selected)
    """
    if len(candidates) <= top_k:
        return candidates

    selected = []
    remaining = list(candidates)

    # 第一条选最相关的
    first = remaining.pop(0)
    selected.append(first)

    while len(selected) < top_k and remaining:
        mmr_scores = []
        for doc in remaining:
            # 相关性: 用已有的向量相似度分数近似
            relevance = doc.metadata.get("score", 0.5)
            # 最大冗余度: 与已选中文档的最大相似度
            max_redundancy = 0.0
            for s in selected:
                sim = _quick_jaccard_similarity(doc.page_content, s.page_content)
                max_redundancy = max(max_redundancy, sim)
            mmr = lambda_param * relevance - (1 - lambda_param) * max_redundancy
            mmr_scores.append(mmr)

        best_idx = mmr_scores.index(max(mmr_scores))
        selected.append(remaining.pop(best_idx))

    return selected


def _quick_jaccard_similarity(text1: str, text2: str) -> float:
    """快速 Jaccard 相似度（基于 unigram 集合）"""
    set1 = set(text1)
    set2 = set(text2)
    if not set1 or not set2:
        return 0.0
    intersection = set1 & set2
    union = set1 | set2
    return len(intersection) / len(union)
