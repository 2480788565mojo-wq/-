"""知识库管理服务"""
import os
import uuid
import asyncio
from typing import List, Optional
from fastapi import UploadFile, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import desc
from app.models.knowledge import KnowledgeDocument, KnowledgeChunk
from app.models.user import User
from app.core.config import settings
from app.rag.loader import load_file, split_documents, create_document_from_text
from app.rag.vectorstore import add_documents_to_vectorstore, delete_documents_from_vectorstore
from app.rag.bm25_index import get_bm25_index, reset_bm25_index
from langchain_core.documents import Document as LCDocument
from loguru import logger


class KnowledgeService:
    """知识库管理服务"""

    @staticmethod
    async def upload_file(db: Session, file: UploadFile, user: User) -> KnowledgeDocument:
        """上传文件并创建知识文档"""
        # 校验文件大小
        file.file.seek(0, 2)
        file_size = file.file.tell()
        file.file.seek(0)
        max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
        if file_size > max_bytes:
            raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                              detail=f"文件大小超过限制({settings.MAX_UPLOAD_SIZE_MB}MB)")

        # 保存文件
        ext = os.path.splitext(file.filename or "")[1].lower()
        saved_filename = f"{uuid.uuid4().hex}{ext}"
        saved_path = os.path.join(settings.UPLOAD_DIR, saved_filename)

        content = await file.read()
        with open(saved_path, "wb") as f:
            f.write(content)

        # 创建数据库记录
        doc_record = KnowledgeDocument(
            filename=file.filename,
            title=os.path.splitext(file.filename)[0] if file.filename else "未命名文档",
            doc_type="file",
            file_type=ext.lstrip("."),
            file_size=file_size,
            file_path=saved_path,
            status="processing",
            uploaded_by=user.id,
        )
        db.add(doc_record)
        db.commit()
        db.refresh(doc_record)

        # 后台异步处理：加载 → 分割 → 向量化（不阻塞请求）
        asyncio.create_task(KnowledgeService._process_document_async(db, doc_record.id))

        return doc_record

    @staticmethod
    async def _process_document_async(db_session_id: None = None, doc_id: int = None):
        """后台任务：异步处理文档（新 DB 会话）"""
        from app.database import SessionLocal
        db = SessionLocal()
        try:
            doc_record = db.query(KnowledgeDocument).filter(KnowledgeDocument.id == doc_id).first()
            if not doc_record:
                return
            await KnowledgeService._process_document(db, doc_record)
        except Exception as e:
            logger.error(f"文档处理失败: {e}")
            doc = db.query(KnowledgeDocument).filter(KnowledgeDocument.id == doc_id).first()
            if doc:
                doc.status = "failed"
                doc.error_message = str(e)
                db.commit()
        finally:
            db.close()

    @staticmethod
    async def create_manual_document(db: Session, title: str, content: str, user: User) -> KnowledgeDocument:
        """手动创建文本文档"""
        if not title.strip():
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="文档标题不能为空")
        if not content.strip():
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="文档内容不能为空")

        doc_record = KnowledgeDocument(
            title=title.strip(),
            content=content,
            doc_type="manual",
            status="processing",
            uploaded_by=user.id,
        )
        db.add(doc_record)
        db.commit()
        db.refresh(doc_record)

        # 后台异步处理
        asyncio.create_task(KnowledgeService._process_manual_document_async(doc_record.id, content))

        return doc_record

    @staticmethod
    async def _process_manual_document_async(doc_id: int, content: str):
        """后台任务：异步处理手动文档"""
        from app.database import SessionLocal
        db = SessionLocal()
        try:
            doc_record = db.query(KnowledgeDocument).filter(KnowledgeDocument.id == doc_id).first()
            if not doc_record:
                return
            await KnowledgeService._process_manual_document(db, doc_record, content)
        except Exception as e:
            logger.error(f"手动文档处理失败: {e}")
            doc = db.query(KnowledgeDocument).filter(KnowledgeDocument.id == doc_id).first()
            if doc:
                doc.status = "failed"
                doc.error_message = str(e)
                db.commit()
        finally:
            db.close()

    @staticmethod
    async def _process_document(db: Session, doc_record: KnowledgeDocument):
        """处理上传的文件文档"""
        # 1. 加载文档
        raw_docs = load_file(doc_record.file_path, doc_record.filename)

        # 2. 分割
        chunks = split_documents(raw_docs, doc_metadata={"title": doc_record.title, "source": doc_record.filename or "file"})

        # 3. 存入向量数据库
        await KnowledgeService._store_chunks(db, doc_record, chunks)

    @staticmethod
    async def _process_manual_document(db: Session, doc_record: KnowledgeDocument, content: str):
        """处理手动录入的文档"""
        # 1. 分割
        chunks = create_document_from_text(content, title=doc_record.title)

        # 2. 存入向量数据库
        await KnowledgeService._store_chunks(db, doc_record, chunks)

    @staticmethod
    async def _store_chunks(db: Session, doc_record: KnowledgeDocument, chunks: List[LCDocument]):
        """存储分块到数据库和向量数据库"""
        # 生成 LangChain 文档（带ID）
        lc_docs = []
        chunk_records = []

        for i, chunk in enumerate(chunks):
            chunk_id = f"doc_{doc_record.id}_chunk_{i}"
            lc_doc = LCDocument(
                page_content=chunk.page_content,
                metadata={
                    **chunk.metadata,
                    "chunk_id": chunk_id,
                    "document_id": str(doc_record.id),
                    "document_title": doc_record.title,
                },
            )
            lc_docs.append(lc_doc)

            chunk_records.append(KnowledgeChunk(
                document_id=doc_record.id,
                chunk_index=i,
                content=chunk.page_content,
                metadata_json=chunk.metadata,
            ))

        # 存入向量数据库
        add_documents_to_vectorstore(lc_docs)

        # 批量存入关系数据库
        db.bulk_save_objects(chunk_records)

        # 更新文档状态
        doc_record.status = "completed"
        doc_record.chunk_count = len(chunks)
        doc_record.char_count = sum(len(c.page_content) for c in chunks)
        db.commit()

        # 重建 BM25 索引
        await KnowledgeService._rebuild_bm25_from_db(db)

        logger.info(f"文档处理完成: {doc_record.title}, {len(chunks)} 个分块")

    @staticmethod
    def list_documents(db: Session, page: int = 1, page_size: int = 20) -> dict:
        """获取知识库文档列表（分页）"""
        offset = (page - 1) * page_size
        total = db.query(KnowledgeDocument).count()
        docs = db.query(KnowledgeDocument).order_by(desc(KnowledgeDocument.created_at)).offset(offset).limit(page_size).all()
        return {
            "total": total,
            "page": page,
            "page_size": page_size,
            "items": [d.to_dict() for d in docs],
        }

    @staticmethod
    def get_document(db: Session, doc_id: int) -> KnowledgeDocument:
        """获取单个文档详情"""
        doc = db.query(KnowledgeDocument).filter(KnowledgeDocument.id == doc_id).first()
        if not doc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="文档不存在")
        return doc

    @staticmethod
    async def delete_document(db: Session, doc_id: int):
        """删除文档（数据库 + 向量数据库）"""
        doc = KnowledgeService.get_document(db, doc_id)

        # 从向量数据库删除
        chunk_ids = [f"doc_{doc.id}_chunk_{i}" for i in range(doc.chunk_count)]
        delete_documents_from_vectorstore(chunk_ids)

        # 删除上传文件
        if doc.file_path and os.path.exists(doc.file_path):
            os.remove(doc.file_path)

        # 从关系数据库删除（级联删除 chunks）
        db.delete(doc)
        db.commit()

        # 重建 BM25 索引
        await KnowledgeService._rebuild_bm25_from_db(db)

        logger.info(f"文档已删除: {doc.title}")

    @staticmethod
    async def _rebuild_bm25_from_db(db: Session):
        """从数据库重建 BM25 索引"""
        try:
            all_chunks = db.query(KnowledgeChunk).join(
                KnowledgeDocument
            ).filter(
                KnowledgeDocument.status == "completed"
            ).all()

            lc_docs = []
            for chunk in all_chunks:
                metadata = chunk.metadata_json or {}
                metadata.update({
                    "chunk_id": f"doc_{chunk.document_id}_chunk_{chunk.chunk_index}",
                    "document_id": str(chunk.document_id),
                })
                lc_docs.append(LCDocument(
                    page_content=chunk.content,
                    metadata=metadata,
                ))

            reset_bm25_index()
            bm25 = get_bm25_index()
            bm25.build_index(lc_docs)
            logger.info(f"BM25 索引已重建: {len(lc_docs)} 个分块")
        except Exception as e:
            logger.error(f"BM25 索引重建失败: {e}")

    @staticmethod
    def get_document_chunks(db: Session, doc_id: int) -> List[dict]:
        """获取文档的所有分块"""
        KnowledgeService.get_document(db, doc_id)  # 确认文档存在
        chunks = db.query(KnowledgeChunk).filter(
            KnowledgeChunk.document_id == doc_id
        ).order_by(KnowledgeChunk.chunk_index).all()
        return [c.to_dict() for c in chunks]
