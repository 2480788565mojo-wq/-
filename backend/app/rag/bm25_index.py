"""BM25 关键词检索索引 — 纯 Python 实现，零外部依赖

用于混合检索中的关键词匹配层，擅长精确匹配：
- 商品型号: "A17 Pro", "RTX 4090"
- 品牌名: "Apple", "华为"
- 规格参数: "256GB", "120Hz"
"""
import math
import re
from collections import defaultdict
from typing import List, Dict, Tuple
from langchain_core.documents import Document
from loguru import logger


class BM25Index:
    """BM25 全文检索索引"""

    def __init__(self, k1: float = 1.5, b: float = 0.75):
        self.k1 = k1  # 词频饱和参数
        self.b = b    # 文档长度归一化参数
        self.documents: List[Document] = []
        self.doc_lengths: List[int] = []
        self.avg_doc_len: float = 0
        self._term_to_doc_freq: Dict[str, int] = defaultdict(int)  # DF
        self._doc_term_freqs: List[Dict[str, int]] = []  # TF per doc
        self._vocab: set = set()
        self._initialized = False

    def tokenize(self, text: str) -> List[str]:
        """中文友好分词：混合 jieba 风格 + 英文 tokenization"""
        # 中文按字符级别 unigram + bigram
        # 英文和数字按空白分词
        tokens = []
        # 提取中文片段和英文/数字片段
        segments = re.findall(r'[一-鿿]+|[a-zA-Z0-9]+|[^\s一-鿿a-zA-Z0-9]', text)
        for seg in segments:
            if re.match(r'[一-鿿]', seg):
                # 中文: unigram + bigram
                for i in range(len(seg)):
                    tokens.append(seg[i])
                    if i < len(seg) - 1:
                        tokens.append(seg[i:i+2])
            elif re.match(r'[a-zA-Z0-9]+', seg):
                # 英文/数字: 转小写
                tokens.append(seg.lower().strip())
        return [t for t in tokens if len(t.strip()) >= 1]

    def build_index(self, documents: List[Document]):
        """构建 BM25 索引"""
        self.documents = documents
        self.doc_lengths = []
        self._doc_term_freqs = []
        self._term_to_doc_freq = defaultdict(int)
        self._vocab = set()

        for doc in documents:
            tokens = self.tokenize(doc.page_content)
            tf = defaultdict(int)
            for t in tokens:
                tf[t] += 1
            self._doc_term_freqs.append(dict(tf))
            self.doc_lengths.append(len(tokens))

            for term in set(tokens):
                self._term_to_doc_freq[term] += 1
                self._vocab.add(term)

        self.avg_doc_len = sum(self.doc_lengths) / max(len(self.doc_lengths), 1)
        self._initialized = True
        logger.info(f"BM25 索引构建完成: {len(documents)} 文档, {len(self._vocab)} 词汇")

    def search(self, query: str, top_k: int = 10) -> List[Tuple[Document, float]]:
        """BM25 检索，返回 (文档, 分数) 列表"""
        if not self._initialized:
            return []

        query_tokens = self.tokenize(query)
        if not query_tokens:
            return []

        N = len(self.documents)
        scores = []

        for i, doc in enumerate(self.documents):
            score = 0.0
            doc_len = self.doc_lengths[i]
            tf_map = self._doc_term_freqs[i]

            for term in query_tokens:
                df = self._term_to_doc_freq.get(term, 0)
                if df == 0:
                    continue
                tf = tf_map.get(term, 0)
                # BM25 公式
                idf = math.log((N - df + 0.5) / (df + 0.5) + 1.0)
                numerator = tf * (self.k1 + 1)
                denominator = tf + self.k1 * (1 - self.b + self.b * doc_len / max(self.avg_doc_len, 1))
                score += idf * numerator / max(denominator, 0.01)

            if score > 0:
                scores.append((doc, score))

        # 按分数降序排序
        scores.sort(key=lambda x: x[1], reverse=True)
        return scores[:top_k]

    def add_documents(self, documents: List[Document]):
        """增量添加文档（重建索引）"""
        all_docs = self.documents + documents
        self.build_index(all_docs)

    def remove_document(self, doc_id: str):
        """移除文档（重建索引）"""
        self.documents = [d for d in self.documents if d.metadata.get("document_id") != doc_id]
        self.build_index(self.documents)


# 全局单例
_bm25_index: BM25Index = None


def get_bm25_index() -> BM25Index:
    global _bm25_index
    if _bm25_index is None:
        _bm25_index = BM25Index()
    return _bm25_index


def reset_bm25_index():
    global _bm25_index
    _bm25_index = None
