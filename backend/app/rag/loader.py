"""文档加载器 — 支持 PDF/Word/Excel/TXT/Markdown/CSV 文件解析

PDF:  pdfplumber（中文+表格优化），失败降级 PyPDF2
Excel: openpyxl（稳定，Windows兼容）
Word:  python-docx
TXT/MD/CSV: LangChain 社区加载器
"""
import os
from typing import List, Optional
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from app.core.config import settings
from loguru import logger


def load_file(file_path: str, original_filename: str) -> List[Document]:
    """根据文件类型加载文档"""
    ext = os.path.splitext(original_filename)[1].lower()

    if ext == ".pdf":
        from app.rag.processors.pdf_processor import load_pdf
        return load_pdf(file_path)

    elif ext in (".xlsx", ".xls"):
        from app.rag.processors.excel_processor import load_excel
        return load_excel(file_path)

    elif ext in (".docx", ".doc"):
        from langchain_community.document_loaders import Docx2txtLoader
        loader = Docx2txtLoader(file_path)
        return loader.load()

    elif ext == ".txt":
        from langchain_community.document_loaders import TextLoader
        loader = TextLoader(file_path, encoding="utf-8")
        return loader.load()

    elif ext == ".md":
        try:
            from langchain_community.document_loaders import UnstructuredMarkdownLoader
            loader = UnstructuredMarkdownLoader(file_path)
            return loader.load()
        except ImportError:
            # 降级为纯文本
            from langchain_community.document_loaders import TextLoader
            loader = TextLoader(file_path, encoding="utf-8")
            return loader.load()

    elif ext == ".csv":
        from langchain_community.document_loaders import CSVLoader
        loader = CSVLoader(file_path, encoding="utf-8")
        return loader.load()

    else:
        # 默认当文本文件处理
        from langchain_community.document_loaders import TextLoader
        try:
            loader = TextLoader(file_path, encoding="utf-8")
            return loader.load()
        except Exception:
            raise ValueError(f"不支持的文件类型: {ext}")


def split_documents(
    documents: List[Document],
    chunk_size: Optional[int] = None,
    chunk_overlap: Optional[int] = None,
    doc_metadata: Optional[dict] = None,
) -> List[Document]:
    """使用 RecursiveCharacterTextSplitter 分割文档"""
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size or settings.CHUNK_SIZE,
        chunk_overlap=chunk_overlap or settings.CHUNK_OVERLAP,
        separators=["\n\n", "\n", "。", "！", "？", "；", ".", "!", "?", ";", " ", ""],
        length_function=len,
    )

    chunks = text_splitter.split_documents(documents)

    # 注入自定义元数据
    if doc_metadata:
        for chunk in chunks:
            chunk.metadata.update(doc_metadata)

    logger.info(f"文档分割完成: {len(documents)} 个原始文档 -> {len(chunks)} 个分块")
    return chunks


def create_document_from_text(
    text: str,
    title: str,
    chunk_size: Optional[int] = None,
    chunk_overlap: Optional[int] = None,
) -> List[Document]:
    """从纯文本创建文档分块（手动录入）"""
    doc = Document(page_content=text, metadata={"title": title, "source": "manual"})
    chunks = split_documents(
        [doc],
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        doc_metadata={"title": title, "source": "manual"},
    )
    return chunks
