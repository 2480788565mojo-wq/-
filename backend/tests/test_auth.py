"""测试 auth API — 注册/登录/改密/权限"""
import pytest


class TestRegister:
    """用户注册测试"""

    def test_register_success(self, client):
        """✅ 正常：注册新用户并返回 token"""
        resp = client.post("/api/auth/register", json={
            "username": "newuser",
            "password": "newpass123",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert "access_token" in data
        assert data["user"]["username"] == "newuser"
        assert data["user"]["role"] == "user"

    def test_register_duplicate(self, client, normal_user):
        """❌ 异常：重复用户名"""
        resp = client.post("/api/auth/register", json={
            "username": "testuser",
            "password": "whatever",
        })
        assert resp.status_code == 409

    def test_register_short_username(self, client):
        """⚠️ 边界：用户名太短"""
        resp = client.post("/api/auth/register", json={
            "username": "a",
            "password": "password123",
        })
        assert resp.status_code == 422

    def test_register_short_password(self, client):
        """⚠️ 边界：密码太短"""
        resp = client.post("/api/auth/register", json={
            "username": "validuser",
            "password": "12345",  # 少于6位
        })
        assert resp.status_code == 422

    def test_register_empty_body(self, client):
        """❌ 异常：空请求体"""
        resp = client.post("/api/auth/register", json={})
        assert resp.status_code == 422


class TestLogin:
    """用户登录测试"""

    def test_login_admin_success(self, client, admin_user):
        """✅ 正常：管理员登录"""
        resp = client.post("/api/auth/login", json={
            "username": "admin",
            "password": "123456",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["user"]["role"] == "admin"

    def test_login_wrong_password(self, client, admin_user):
        """❌ 异常：密码错误"""
        resp = client.post("/api/auth/login", json={
            "username": "admin",
            "password": "wrongpassword",
        })
        assert resp.status_code == 401

    def test_login_nonexistent_user(self, client):
        """❌ 异常：用户不存在"""
        resp = client.post("/api/auth/login", json={
            "username": "nobody",
            "password": "whatever",
        })
        assert resp.status_code == 401

    def test_login_empty_credentials(self, client):
        """❌ 异常：空凭据"""
        resp = client.post("/api/auth/login", json={})
        assert resp.status_code == 422


class TestGetMe:
    """获取当前用户信息测试"""

    def test_get_me_with_token(self, client, auth_headers):
        """✅ 正常：带 token 获取用户信息"""
        resp = client.get("/api/auth/me", headers=auth_headers)
        assert resp.status_code == 200
        assert resp.json()["username"] == "admin"

    def test_get_me_without_token(self, client):
        """❌ 异常：无 token 访问"""
        resp = client.get("/api/auth/me")
        assert resp.status_code == 403

    def test_get_me_invalid_token(self, client):
        """❌ 异常：无效 token"""
        resp = client.get("/api/auth/me", headers={"Authorization": "Bearer invalid"})
        assert resp.status_code == 401


class TestChangePassword:
    """修改密码测试"""

    def test_change_password_success(self, client, user_auth_headers):
        """✅ 正常：修改密码成功"""
        resp = client.put("/api/auth/change-password", json={
            "old_password": "testpass123",
            "new_password": "newpass456",
        }, headers=user_auth_headers)
        assert resp.status_code == 200

        # 用新密码登录
        resp2 = client.post("/api/auth/login", json={
            "username": "testuser",
            "password": "newpass456",
        })
        assert resp2.status_code == 200

    def test_change_password_wrong_old(self, client, user_auth_headers):
        """❌ 异常：原密码错误"""
        resp = client.put("/api/auth/change-password", json={
            "old_password": "wrongoldpass",
            "new_password": "newpass456",
        }, headers=user_auth_headers)
        assert resp.status_code == 400

    def test_change_password_short_new(self, client, user_auth_headers):
        """⚠️ 边界：新密码太短"""
        resp = client.put("/api/auth/change-password", json={
            "old_password": "testpass123",
            "new_password": "12345",
        }, headers=user_auth_headers)
        assert resp.status_code == 422
