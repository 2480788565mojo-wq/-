"""Excel 处理器 — 基于 openpyxl 的稳定 Excel 解析

替代 UnstructuredExcelLoader（Windows 下依赖 libmagic 经常失败）。
直接将表格行转为结构化文本，保留语义关系。
"""
from typing import List
from langchain_core.documents import Document
from loguru import logger


def load_excel(file_path: str) -> List[Document]:
    """使用 openpyxl 解析 Excel 文件

    每个 Sheet 生成一个 Document，每行转为:
    "列名1: 值1 | 列名2: 值2 | ..."

    Args:
        file_path: Excel 文件路径

    Returns:
        LangChain Document 列表
    """
    try:
        import openpyxl
    except ImportError:
        raise ImportError("openpyxl 未安装，请执行: pip install openpyxl")

    documents = []
    wb = openpyxl.load_workbook(file_path, read_only=True, data_only=True)

    for sheet_name in wb.sheetnames:
        ws = wb[sheet_name]
        rows = list(ws.iter_rows(min_row=1, values_only=True))

        if not rows:
            continue

        # 第一行作为表头
        headers = [str(h).strip() if h else f"列{i+1}" for i, h in enumerate(rows[0])]

        lines = []
        for row in rows[1:]:
            values = [str(v).strip() if v is not None else "" for v in row]
            if not any(values):  # 跳过全空行
                continue
            # 构建结构化文本
            parts = [f"{headers[i]}: {values[i]}" for i in range(min(len(headers), len(values))) if values[i]]
            if parts:
                lines.append(" | ".join(parts))

        if lines:
            content = f"【Sheet: {sheet_name}】\n" + "\n".join(lines)
            documents.append(Document(
                page_content=content,
                metadata={
                    "sheet_name": sheet_name,
                    "row_count": len(lines),
                    "source_type": "excel",
                },
            ))

    wb.close()
    logger.info(f"Excel 解析完成: {len(wb.sheetnames)} 个 Sheet, {len(documents)} 个文档")
    return documents
