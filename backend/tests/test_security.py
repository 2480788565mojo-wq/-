"""测试 security.py — 密码哈希和 JWT 令牌"""
import pytest
from app.core.security import hash_password, verify_password, create_access_token, decode_access_token


class TestPasswordHashing:
    """密码哈希测试"""

    def test_hash_different_from_original(self):
        """✅ 正常：哈希后与原密码不同"""
        hashed = hash_password("mypassword")
        assert hashed != "mypassword"
        assert len(hashed) > 20

    def test_verify_correct_password(self):
        """✅ 正常：正确密码验证通过"""
        hashed = hash_password("secret123")
        assert verify_password("secret123", hashed) is True

    def test_verify_wrong_password(self):
        """⚠️ 边界：错误密码验证失败"""
        hashed = hash_password("secret123")
        assert verify_password("wrongpassword", hashed) is False

    def test_same_password_different_hash(self):
        """✅ 正常：相同密码两次哈希结果不同（盐不同）"""
        h1 = hash_password("samepass")
        h2 = hash_password("samepass")
        assert h1 != h2
        # 但都能验证通过
        assert verify_password("samepass", h1)
        assert verify_password("samepass", h2)

    def test_empty_password(self):
        """⚠️ 边界：空密码"""
        hashed = hash_password("")
        assert verify_password("", hashed) is True
        assert verify_password("x", hashed) is False

    def test_long_password(self):
        """⚠️ 边界：超长密码"""
        long_pass = "a" * 200
        hashed = hash_password(long_pass)
        assert verify_password(long_pass, hashed) is True

    def test_unicode_password(self):
        """✅ 正常：中文密码"""
        hashed = hash_password("密码123!@#")
        assert verify_password("密码123!@#", hashed) is True


class TestJWTToken:
    """JWT 令牌测试"""

    def test_create_and_decode_token(self):
        """✅ 正常：创建令牌并解码"""
        token = create_access_token({"sub": "1", "role": "user"})
        payload = decode_access_token(token)
        assert payload is not None
        assert payload["sub"] == "1"
        assert payload["role"] == "user"

    def test_invalid_token(self):
        """❌ 异常：无效令牌"""
        payload = decode_access_token("invalid.token.here")
        assert payload is None

    def test_empty_token(self):
        """❌ 异常：空令牌"""
        payload = decode_access_token("")
        assert payload is None

    def test_tampered_token(self):
        """❌ 异常：被篡改的令牌（修改 payload 部分）"""
        token = create_access_token({"sub": "1"})
        # 在中间修改多个字符确保签名验证失败
        parts = token.split(".")
        tampered = parts[0] + "." + parts[1] + "x" + "." + parts[2]
        payload = decode_access_token(tampered)
        assert payload is None

    def test_token_contains_expiry(self):
        """✅ 正常：令牌包含过期时间"""
        token = create_access_token({"sub": "42"})
        payload = decode_access_token(token)
        assert "exp" in payload

    def test_token_type_access(self):
        """✅ 正常：令牌类型为 access"""
        token = create_access_token({"sub": "1"})
        payload = decode_access_token(token)
        assert payload["type"] == "access"
