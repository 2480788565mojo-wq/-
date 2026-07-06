"""测试 BM25 索引 — 构建、检索、增删"""
import pytest
from langchain_core.documents import Document
from app.rag.bm25_index import BM25Index, get_bm25_index, reset_bm25_index


class TestBM25Index:
    """BM25 索引测试"""

    @pytest.fixture
    def sample_docs(self):
        """创建测试文档"""
        return [
            Document(page_content="iPhone 15 Pro 搭载 A17 Pro 芯片，起售价 7999 元", metadata={"title": "iPhone 15"}),
            Document(page_content="华为 Mate 60 Pro 支持卫星通话，价格 6999 元", metadata={"title": "华为 Mate 60"}),
            Document(page_content="小米 14 采用骁龙 8 Gen 3 处理器，售价 3999 元", metadata={"title": "小米 14"}),
            Document(page_content="iPhone 15 Pro Max 屏幕 6.7 英寸，电池续航提升", metadata={"title": "iPhone 15 Pro Max"}),
        ]

    @pytest.fixture
    def index(self, sample_docs):
        """构建好的 BM25 索引"""
        reset_bm25_index()
        idx = get_bm25_index()
        idx.build_index(sample_docs)
        return idx

    def test_build_index(self, index):
        """✅ 正常：构建索引"""
        assert len(index.documents) == 4
        assert len(index._vocab) > 0

    def test_search_by_product_name(self, index):
        """✅ 正常：按商品名搜索"""
        results = index.search("iPhone", top_k=3)
        assert len(results) > 0
        # iPhone 相关文档应该排在前面
        assert any("iPhone" in doc.page_content for doc, _ in results)

    def test_search_by_spec(self, index):
        """✅ 正常：按规格搜索"""
        results = index.search("芯片", top_k=3)
        assert len(results) > 0
        assert any("芯片" in doc.page_content for doc, _ in results)

    def test_search_no_match(self, index):
        """⚠️ 边界：无匹配"""
        results = index.search("xyz不存在的商品999")
        assert len(results) == 0

    def test_search_empty_query(self, index):
        """❌ 异常：空查询"""
        results = index.search("")
        assert len(results) == 0

    def test_search_english_keyword(self, index):
        """✅ 正常：英文关键词"""
        results = index.search("Pro")
        assert len(results) > 0

    def test_search_number(self, index):
        """✅ 正常：数字搜索（价格/型号）"""
        results = index.search("7999")
        assert len(results) > 0
        # 应该匹配到 iPhone 15 Pro
        assert any("7999" in doc.page_content for doc, _ in results)

    def test_add_documents(self, index, sample_docs):
        """✅ 正常：增量添加文档"""
        new_doc = Document(page_content="OPPO Find X7 搭载天玑 9300，售价 4599 元", metadata={"title": "OPPO Find X7"})
        index.add_documents([new_doc])
        assert len(index.documents) == 5
        results = index.search("OPPO")
        assert len(results) == 1

    def test_remove_document(self, index):
        """✅ 正常：移除文档"""
        doc_id = index.documents[0].metadata.get("document_id", "0")
        # 设置 metadata 使得移除生效
        index.documents[0].metadata["document_id"] = "test_doc_0"
        index.remove_document("test_doc_0")
        assert len(index.documents) == 3  # 少了一个

    def test_empty_index_search(self):
        """⚠️ 边界：空索引搜索"""
        reset_bm25_index()
        idx = get_bm25_index()
        results = idx.search("anything")
        assert results == []

    def test_score_ordering(self, index):
        """✅ 正常：分数从高到低排列"""
        results = index.search("iPhone", top_k=4)
        scores = [score for _, score in results]
        assert scores == sorted(scores, reverse=True)

    def test_chinese_tokenization(self, index):
        """✅ 正常：中文分词"""
        results = index.search("华为")
        assert len(results) > 0
        assert any("华为" in doc.page_content for doc, _ in results)

    def test_mixed_language_search(self, index):
        """✅ 正常：中英混合搜索"""
        results = index.search("iPhone 芯片")
        assert len(results) > 0
