"""Pytest fixtures — 为所有测试提供数据库和客户端"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.core.security import hash_password
from app.models.user import User, UserRole

# 使用内存 SQLite 数据库进行测试
TEST_DB_URL = "sqlite:///:memory:"

engine = create_engine(
    TEST_DB_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(autouse=True)
def setup_db():
    """每个测试前创建表，测试后清理"""
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def db():
    """获取测试数据库会话"""
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def client(db):
    """获取带测试数据库的 FastAPI TestClient"""
    def override_get_db():
        try:
            yield db
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture
def admin_user(db):
    """创建管理员用户并返回"""
    user = User(
        username="admin",
        hashed_password=hash_password("123456"),
        role=UserRole.admin,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@pytest.fixture
def normal_user(db):
    """创建普通用户"""
    user = User(
        username="testuser",
        hashed_password=hash_password("testpass123"),
        role=UserRole.user,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@pytest.fixture
def admin_token(client, admin_user):
    """获取管理员 JWT token"""
    resp = client.post("/api/auth/login", json={"username": "admin", "password": "123456"})
    return resp.json()["access_token"]


@pytest.fixture
def user_token(client, normal_user):
    """获取普通用户 JWT token"""
    resp = client.post("/api/auth/login", json={"username": "testuser", "password": "testpass123"})
    return resp.json()["access_token"]


@pytest.fixture
def auth_headers(admin_token):
    """管理员认证头"""
    return {"Authorization": f"Bearer {admin_token}"}


@pytest.fixture
def user_auth_headers(user_token):
    """普通用户认证头"""
    return {"Authorization": f"Bearer {user_token}"}
