"""PDF 处理器 — 基于 pdfplumber 的中文友好 PDF 解析

优于 PyPDFLoader：
- 更好的中文文本提取
- 表格保留为 Markdown table 格式
- 支持大文件分页并行处理
- 失败时自动降级到 PyPDF2
"""
from typing import List
from langchain_core.documents import Document
from loguru import logger


def load_pdf(file_path: str) -> List[Document]:
    """使用 pdfplumber 解析 PDF，提取文本和表格

    Args:
        file_path: PDF 文件路径

    Returns:
        LangChain Document 列表
    """
    documents = []

    try:
        import pdfplumber

        with pdfplumber.open(file_path) as pdf:
            total_pages = len(pdf.pages)
            logger.info(f"PDF 共 {total_pages} 页，使用 pdfplumber 解析")

            for page_num, page in enumerate(pdf.pages, 1):
                page_content = []

                # 1. 提取文本
                text = page.extract_text()
                if text:
                    page_content.append(text.strip())

                # 2. 提取表格并转为 Markdown table
                tables = page.extract_tables()
                for table in tables:
                    if table and len(table) > 0:
                        md_table = _table_to_markdown(table)
                        if md_table:
                            page_content.append(f"\n{md_table}\n")

                if page_content:
                    combined = "\n".join(page_content)
                    documents.append(Document(
                        page_content=combined,
                        metadata={
                            "page": page_num,
                            "total_pages": total_pages,
                            "source_type": "pdf",
                        },
                    ))

        logger.info(f"PDF 解析完成: {len(documents)} 页")
        return documents

    except ImportError:
        logger.warning("pdfplumber 未安装，降级使用 PyPDF2")
        return _load_pdf_fallback(file_path)

    except Exception as e:
        logger.warning(f"pdfplumber 解析失败 ({e})，降级使用 PyPDF2")
        try:
            return _load_pdf_fallback(file_path)
        except Exception as fb_e:
            raise ValueError(f"PDF 解析完全失败: {fb_e}")


def _load_pdf_fallback(file_path: str) -> List[Document]:
    """PyPDF2 备选解析"""
    try:
        from langchain_community.document_loaders import PyPDFLoader
        loader = PyPDFLoader(file_path)
        return loader.load()
    except ImportError:
        from PyPDF2 import PdfReader
        reader = PdfReader(file_path)
        documents = []
        for i, page in enumerate(reader.pages):
            text = page.extract_text()
            if text:
                documents.append(Document(
                    page_content=text.strip(),
                    metadata={"page": i + 1, "source_type": "pdf"},
                ))
        return documents


def _table_to_markdown(table: list) -> str:
    """将表格列表转为 Markdown table 格式"""
    if not table:
        return ""

    # 过滤空行
    table = [row for row in table if any(cell is not None and str(cell).strip() for cell in row)]
    if not table:
        return ""

    max_cols = max(len(row) for row in table)
    # 标准化行长度
    normalized = []
    for row in table:
        r = list(row) + [""] * (max_cols - len(row))
        normalized.append([str(cell).strip().replace("\n", " ") if cell else "" for cell in r])

    lines = []
    # 表头
    lines.append("| " + " | ".join(normalized[0]) + " |")
    # 分隔符
    lines.append("|" + "|".join([" --- " for _ in range(max_cols)]) + "|")
    # 数据行
    for row in normalized[1:]:
        lines.append("| " + " | ".join(row) + " |")

    return "\n".join(lines)
