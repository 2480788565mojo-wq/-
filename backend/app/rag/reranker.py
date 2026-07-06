"""Rerank 接口 — 预留扩展点

当前使用 MMR + 混合检索替代 Rerank（零成本）。
答辩后可接入阿里云百炼 gte-rerank 或开源 BGE-Reranker。

接入方式：
1. 实现 Reranker 子类
2. 在 config.py 设置 RERANK_ENABLED=True
"""
from typing import List
from langchain_core.documents import Document
from abc import ABC, abstractmethod


class BaseReranker(ABC):
    """Rerank 基类"""

    @abstractmethod
    def rerank(self, query: str, documents: List[Document], top_k: int = 5) -> List[Document]:
        """对候选文档重排序"""
        ...


class NoOpReranker(BaseReranker):
    """空操作 Reranker — MMR 已做去重，此处透传"""

    def rerank(self, query: str, documents: List[Document], top_k: int = 5) -> List[Document]:
        return documents[:top_k]


class DashScopeReranker(BaseReranker):
    """阿里云百炼 Rerank — 预留实现（需额外 API 付费）

    接入方法:
    1. pip install dashscope
    2. 设置 DASHSCOPE_API_KEY
    3. 调用 dashscope.TextReRank.call(...)
    """

    def rerank(self, query: str, documents: List[Document], top_k: int = 5) -> List[Document]:
        # TODO: 接入 DashScope rerank API
        # from http import HTTPStatus
        # from dashscope import TextReRank
        # response = TextReRank.call(
        #     model="gte-rerank",
        #     query=query,
        #     documents=[d.page_content for d in documents],
        #     top_n=top_k,
        # )
        # ...排序后返回
        return documents[:top_k]


# 全局 ReRanker 实例
_reranker: BaseReranker = NoOpReranker()


def get_reranker() -> BaseReranker:
    return _reranker


def set_reranker(reranker: BaseReranker):
    global _reranker
    _reranker = reranker
