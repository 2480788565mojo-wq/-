"""会话管理服务"""
from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import desc
from fastapi import HTTPException, status
from app.models.conversation import Conversation
from app.models.message import Message
from app.models.user import User
from loguru import logger


class ConversationService:
    """会话管理服务"""

    @staticmethod
    def create_conversation(db: Session, user: User, title: str = "新会话") -> Conversation:
        """创建新会话"""
        conv = Conversation(user_id=user.id, title=title[:200] if title else "新会话")
        db.add(conv)
        db.commit()
        db.refresh(conv)
        logger.info(f"用户 {user.username} 创建会话: {conv.id}")
        return conv

    @staticmethod
    def list_conversations(db: Session, user: User, page: int = 1, page_size: int = 50) -> dict:
        """获取用户的会话列表（按更新时间倒序）"""
        offset = (page - 1) * page_size
        query = db.query(Conversation).filter(Conversation.user_id == user.id)
        total = query.count()
        convs = query.order_by(desc(Conversation.updated_at)).offset(offset).limit(page_size).all()
        return {
            "total": total,
            "page": page,
            "page_size": page_size,
            "items": [c.to_dict() for c in convs],
        }

    @staticmethod
    def get_conversation(db: Session, conv_id: int, user: User) -> Conversation:
        """获取单个会话（验证所有权）"""
        conv = db.query(Conversation).filter(Conversation.id == conv_id).first()
        if not conv:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="会话不存在")
        if conv.user_id != user.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="无权访问此会话")
        return conv

    @staticmethod
    def update_conversation_title(db: Session, conv_id: int, user: User, title: str) -> Conversation:
        """更新会话标题"""
        conv = ConversationService.get_conversation(db, conv_id, user)
        conv.title = title[:200]
        db.commit()
        db.refresh(conv)
        return conv

    @staticmethod
    def delete_conversation(db: Session, conv_id: int, user: User):
        """删除会话"""
        conv = ConversationService.get_conversation(db, conv_id, user)
        db.delete(conv)
        db.commit()
        logger.info(f"会话 {conv_id} 已删除")

    @staticmethod
    def get_messages(db: Session, conv_id: int, user: User) -> List[dict]:
        """获取会话的所有消息"""
        conv = ConversationService.get_conversation(db, conv_id, user)
        messages = db.query(Message).filter(
            Message.conversation_id == conv.id
        ).order_by(Message.created_at).all()
        return [m.to_dict() for m in messages]

    @staticmethod
    def add_message(
        db: Session, conv_id: int, user: User, role: str, content: str, citations: Optional[list] = None
    ) -> Message:
        """添加消息到会话"""
        conv = ConversationService.get_conversation(db, conv_id, user)
        msg = Message(
            conversation_id=conv.id,
            role=role,
            content=content,
            citations=citations,
        )
        db.add(msg)
        # 自动更新会话标题（取第一条用户消息前30字符）
        if role == "user" and conv.title == "新会话":
            conv.title = content[:30] + ("..." if len(content) > 30 else "")
        db.commit()
        db.refresh(msg)
        return msg

    @staticmethod
    def get_conversation_history(db: Session, conv_id: int, user: User) -> List[dict]:
        """获取会话历史（用于 RAG 上下文）"""
        messages = ConversationService.get_messages(db, conv_id, user)
        return [
            {"role": m["role"], "content": m["content"]}
            for m in messages[-20:]  # 最近20条消息
        ]
