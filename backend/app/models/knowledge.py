"""知识库文档和分块模型"""
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, JSON, Float
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base


class KnowledgeDocument(Base):
    __tablename__ = "knowledge_documents"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    filename = Column(String(500), nullable=True)  # 原始文件名
    title = Column(String(500), nullable=False)  # 文档标题
    content = Column(Text, nullable=True)  # 原始文本内容
    doc_type = Column(String(20), default="manual", nullable=False)  # "file" | "manual"
    file_type = Column(String(20), nullable=True)  # pdf/docx/xlsx/txt/md
    file_size = Column(Integer, nullable=True)  # 文件大小(bytes)
    file_path = Column(String(1000), nullable=True)  # 服务端存储路径
    chunk_count = Column(Integer, default=0)
    char_count = Column(Integer, default=0)  # 总字符数
    status = Column(String(20), default="processing", nullable=False)  # processing/completed/failed
    error_message = Column(Text, nullable=True)
    uploaded_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # 关联
    uploader = relationship("User", back_populates="knowledge_documents")
    chunks = relationship("KnowledgeChunk", back_populates="document", cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "id": self.id,
            "filename": self.filename,
            "title": self.title,
            "doc_type": self.doc_type,
            "file_type": self.file_type,
            "file_size": self.file_size,
            "chunk_count": self.chunk_count,
            "char_count": self.char_count,
            "status": self.status,
            "error_message": self.error_message,
            "uploaded_by": self.uploaded_by,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class KnowledgeChunk(Base):
    __tablename__ = "knowledge_chunks"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    document_id = Column(Integer, ForeignKey("knowledge_documents.id", ondelete="CASCADE"), nullable=False, index=True)
    chunk_index = Column(Integer, nullable=False)
    content = Column(Text, nullable=False)
    metadata_json = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # 关联
    document = relationship("KnowledgeDocument", back_populates="chunks")

    def to_dict(self):
        return {
            "id": self.id,
            "document_id": self.document_id,
            "chunk_index": self.chunk_index,
            "content": self.content,
            "metadata": self.metadata_json or {},
        }
