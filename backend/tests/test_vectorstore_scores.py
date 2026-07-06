"""测试 ChromaDB 分数归一化 — TDD RED 阶段

Bug: ChromaDB similarity_search_with_score 返回 L2 距离值（越小越相似），
但代码当作余弦相似度（越大越好），导致：
1. 相关度显示 >100%
2. 阈值比较反向（不相似的反而通过）
"""
import pytest
from unittest.mock import patch, MagicMock
from langchain_core.documents import Document
from app.rag.vectorstore import search_similar


class TestChromaDBScores:
    """验证 ChromaDB 分数被正确归一化为相似度 [0, 1]"""

    def test_score_normalization_low_distance_means_high_similarity(self):
        """✅ 距离 0（完全相同）→ 相似度接近 1.0"""
        mock_docs = [
            (Document(page_content="完全匹配的内容", metadata={"title": "测试"}),
             0.01),  # 非常小的L2距离 = 非常相似
        ]
        with patch('app.rag.vectorstore.get_vectorstore') as mock_vs:
            mock_vs.return_value.similarity_search_with_score.return_value = mock_docs
            results = search_similar("测试查询", top_k=1)
            assert len(results) > 0
            score = results[0].metadata.get("score", 0)
            # 距离 0.01 → 相似度应该 > 0.9
            assert score > 0.9, f"Expected score > 0.9 for distance 0.01, got {score}"

    def test_score_normalization_medium_distance(self):
        """✅ 距离 1.0 → 相似度 0.5（低于默认阈值 0.7，应被过滤）"""
        mock_docs = [
            (Document(page_content="部分相关", metadata={"title": "测试"}),
             1.0),
        ]
        with patch('app.rag.vectorstore.get_vectorstore') as mock_vs:
            mock_vs.return_value.similarity_search_with_score.return_value = mock_docs
            results = search_similar("测试查询", top_k=1)
            # 相似度 0.5 < 阈值 0.7 → 被过滤，结果为空
            assert len(results) == 0, \
                f"Similarity 0.5 should be below threshold 0.7, got {len(results)} results"

    def test_score_normalization_high_distance_low_similarity(self):
        """✅ 距离很大（非常不相似）→ 相似度接近 0"""
        mock_docs = [
            (Document(page_content="完全不相关", metadata={"title": "测试"}),
             1.9),  # 很大的L2距离
        ]
        with patch('app.rag.vectorstore.get_vectorstore') as mock_vs:
            mock_vs.return_value.similarity_search_with_score.return_value = mock_docs
            results = search_similar("测试查询", top_k=1)
            # 距离 1.9 >= 阈值 0.7，但这是距离值不是相似度
            # 归一化后相似度应该 < 0.2，会被阈值过滤掉
            # 所以结果应该为空！
            assert len(results) == 0, \
                f"Distance 1.9 should be filtered out (low similarity), got {len(results)} results"

    def test_score_in_range_zero_to_one(self):
        """✅ 所有分数必须在 [0, 1] 范围内"""
        mock_docs = [
            (Document(page_content="A", metadata={"title": "T"}),
             0.3),
            (Document(page_content="B", metadata={"title": "T"}),
             0.8),
            (Document(page_content="C", metadata={"title": "T"}),
             0.01),
        ]
        with patch('app.rag.vectorstore.get_vectorstore') as mock_vs:
            mock_vs.return_value.similarity_search_with_score.return_value = mock_docs
            results = search_similar("测试", top_k=3)
            for doc in results:
                score = doc.metadata.get("score", 0)
                assert 0.0 <= score <= 1.0, \
                    f"Score {score} should be in [0, 1] range"
                # 分数不应该是百分比（不大于 1）
                assert score <= 1.0

    def test_threshold_filters_low_similarity(self):
        """✅ 低于阈值的低相似度结果应被过滤"""
        mock_docs = [
            (Document(page_content="高度相关", metadata={"title": "T"}),
             0.2),  # 距离小 = 相似度高 → 应保留
            (Document(page_content="不太相关", metadata={"title": "T"}),
             1.5),  # 距离大 = 相似度低 → 应过滤
            (Document(page_content="非常不相关", metadata={"title": "T"}),
             1.8),  # 距离很大 → 应过滤
        ]
        with patch('app.rag.vectorstore.get_vectorstore') as mock_vs:
            mock_vs.return_value.similarity_search_with_score.return_value = mock_docs
            results = search_similar("测试", top_k=3)
            # 只有距离 0.2（归一化后高相似度）的应该保留
            assert len(results) == 1, \
                f"Expected 1 result after threshold filtering, got {len(results)}"
            assert "高度相关" in results[0].page_content
