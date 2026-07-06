"""用户认证服务"""
from typing import Optional
from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from app.models.user import User, UserRole
from app.core.security import hash_password, verify_password, create_access_token
from app.core.config import settings
from loguru import logger


class AuthService:
    """认证服务"""

    @staticmethod
    def register(db: Session, username: str, password: str) -> User:
        """用户注册"""
        # 检查用户名是否已存在
        existing = db.query(User).filter(User.username == username).first()
        if existing:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="用户名已存在")

        # 用户名长度校验
        if len(username) < 2 or len(username) > 50:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="用户名长度需在2-50个字符之间")

        # 密码强度校验
        if len(password) < 6:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="密码长度不能少于6位")

        user = User(username=username, hashed_password=hash_password(password), role=UserRole.user)
        db.add(user)
        db.commit()
        db.refresh(user)
        logger.info(f"新用户注册: {username}")
        return user

    @staticmethod
    def login(db: Session, username: str, password: str) -> dict:
        """用户登录，返回 JWT token"""
        user = db.query(User).filter(User.username == username).first()
        if not user:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="用户名或密码错误")

        if not verify_password(password, user.hashed_password):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="用户名或密码错误")

        access_token = create_access_token(data={"sub": str(user.id), "role": user.role.value})
        logger.info(f"用户登录: {username}")
        return {
            "access_token": access_token,
            "token_type": "bearer",
            "user": user.to_dict(),
        }

    @staticmethod
    def change_password(db: Session, user: User, old_password: str, new_password: str):
        """修改密码"""
        if not verify_password(old_password, user.hashed_password):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="原密码错误")

        if len(new_password) < 6:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="新密码长度不能少于6位")

        user.hashed_password = hash_password(new_password)
        db.commit()
        logger.info(f"用户 {user.username} 修改了密码")

    @staticmethod
    def get_user_info(user: User) -> dict:
        """获取当前用户信息"""
        return user.to_dict()
