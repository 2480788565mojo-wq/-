"""认证相关 API 路由"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from app.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.services.auth_service import AuthService

router = APIRouter(prefix="/api/auth", tags=["认证"])

# --- Request/Response Schemas ---

class RegisterRequest(BaseModel):
    username: str = Field(..., min_length=2, max_length=50, description="用户名")
    password: str = Field(..., min_length=6, max_length=100, description="密码")

class LoginRequest(BaseModel):
    username: str = Field(..., description="用户名")
    password: str = Field(..., description="密码")

class ChangePasswordRequest(BaseModel):
    old_password: str = Field(..., description="原密码")
    new_password: str = Field(..., min_length=6, max_length=100, description="新密码")

class TokenResponse(BaseModel):
    access_token: str
    token_type: str
    user: dict

class UserInfoResponse(BaseModel):
    id: int
    username: str
    role: str
    created_at: str


# --- API Endpoints ---

@router.post("/register", response_model=TokenResponse, summary="用户注册")
def register(req: RegisterRequest, db: Session = Depends(get_db)):
    """注册新用户，返回 JWT token 并自动登录"""
    user = AuthService.register(db, req.username, req.password)
    # 注册后自动登录
    return AuthService.login(db, req.username, req.password)


@router.post("/login", response_model=TokenResponse, summary="用户登录")
def login(req: LoginRequest, db: Session = Depends(get_db)):
    """用户登录，返回 JWT token"""
    return AuthService.login(db, req.username, req.password)


@router.get("/me", response_model=UserInfoResponse, summary="获取当前用户信息")
def get_me(current_user: User = Depends(get_current_user)):
    """获取当前登录用户的信息"""
    return AuthService.get_user_info(current_user)


@router.put("/change-password", summary="修改密码")
def change_password(
    req: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """修改当前用户的登录密码"""
    AuthService.change_password(db, current_user, req.old_password, req.new_password)
    return {"message": "密码修改成功"}
