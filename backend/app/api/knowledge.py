"""知识库管理 API 路由（仅管理员）"""
from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import Optional, List
from app.database import get_db
from app.core.deps import get_admin_user
from app.models.user import User
from app.services.knowledge_service import KnowledgeService

router = APIRouter(prefix="/api/knowledge", tags=["知识库管理"])


class ManualDocumentRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=500, description="文档标题")
    content: str = Field(..., min_length=1, description="文档内容")


@router.post("/upload", summary="上传文件文档")
async def upload_document(
    file: UploadFile = File(..., description="上传文件"),
    admin: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    """上传文档文件（PDF/Word/Excel/TXT/MD），自动解析和向量化"""
    # 校验文件类型
    allowed_ext = {".pdf", ".docx", ".doc", ".xlsx", ".xls", ".txt", ".md", ".csv"}
    filename = file.filename or ""
    ext = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in allowed_ext:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"不支持的文件类型: {ext}，支持的类型: {', '.join(allowed_ext)}",
        )

    doc = await KnowledgeService.upload_file(db, file, admin)
    return {"message": "文档上传成功，正在处理中", "document": doc.to_dict()}


@router.post("/manual", summary="手动录入文档")
async def create_manual_document(
    req: ManualDocumentRequest,
    admin: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    """手动录入文本知识文档"""
    doc = await KnowledgeService.create_manual_document(db, req.title, req.content, admin)
    return {"message": "文档创建成功", "document": doc.to_dict()}


@router.get("/documents", summary="获取文档列表")
def list_documents(
    page: int = 1,
    page_size: int = 20,
    admin: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    """获取知识库文档列表（分页）"""
    return KnowledgeService.list_documents(db, page, page_size)


@router.get("/documents/{doc_id}", summary="获取文档详情")
def get_document(
    doc_id: int,
    admin: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    """获取单个文档的详细信息"""
    doc = KnowledgeService.get_document(db, doc_id)
    chunks = KnowledgeService.get_document_chunks(db, doc_id)
    return {"document": doc.to_dict(), "chunks": chunks}


@router.delete("/documents/{doc_id}", summary="删除文档")
async def delete_document(
    doc_id: int,
    admin: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    """删除文档（同时删除向量数据和上传文件）"""
    await KnowledgeService.delete_document(db, doc_id)
    return {"message": "文档已删除"}


@router.get("/stats", summary="知识库统计")
def get_knowledge_stats(
    admin: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    """获取知识库统计信息"""
    from app.models.knowledge import KnowledgeDocument
    total = db.query(KnowledgeDocument).count()
    completed = db.query(KnowledgeDocument).filter(KnowledgeDocument.status == "completed").count()
    processing = db.query(KnowledgeDocument).filter(KnowledgeDocument.status == "processing").count()
    failed = db.query(KnowledgeDocument).filter(KnowledgeDocument.status == "failed").count()
    total_chunks = sum(
        doc.chunk_count for doc in db.query(KnowledgeDocument).filter(KnowledgeDocument.status == "completed").all()
    )
    return {
        "total_documents": total,
        "completed": completed,
        "processing": processing,
        "failed": failed,
        "total_chunks": total_chunks,
    }
