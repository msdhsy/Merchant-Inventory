"""
第 2 类测试：安全模块测试（密码哈希 + JWT）

学习点：
  - 密码不能明文存储，必须用 bcrypt 哈希
  - 测试要覆盖：正确密码、错误密码、空密码、超长密码
  - JWT 测试要覆盖：签发、验证、过期、篡改

运行方式：
  pytest tests/test_security.py -v
"""
import pytest
from datetime import datetime, timedelta, timezone

from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    decode_access_token,
)


# ============================================================
# 密码哈希测试
# ============================================================

class TestPasswordHash:
    """测试 bcrypt 密码哈希"""

    def test_hash_and_verify_correct(self):
        """正确密码能验证通过"""
        password = "my_secret_123"
        hashed = hash_password(password)
        assert verify_password(password, hashed) is True

    def test_wrong_password_fails(self):
        """错误密码验证失败"""
        hashed = hash_password("correct_password")
        assert verify_password("wrong_password", hashed) is False

    def test_hash_is_different_each_time(self):
        """同样的密码，每次哈希结果不同（因为有随机盐值）"""
        password = "same_password"
        hash1 = hash_password(password)
        hash2 = hash_password(password)
        assert hash1 != hash2  # 盐值不同 → 哈希不同
        # 但都能验证通过
        assert verify_password(password, hash1) is True
        assert verify_password(password, hash2) is True

    def test_hash_is_not_plaintext(self):
        """哈希值不等于明文"""
        password = "plaintext_password"
        hashed = hash_password(password)
        assert hashed != password

    def test_long_password_truncated(self):
        """超长密码被截断到 72 字节（bcrypt 限制）"""
        long_password = "a" * 200
        hashed = hash_password(long_password)
        # 截断后的密码能验证
        assert verify_password(long_password, hashed) is True
        # 但只匹配前 72 字节
        assert verify_password("a" * 72, hashed) is True

    def test_empty_password(self):
        """空密码也能哈希（虽然不应该允许）"""
        hashed = hash_password("")
        assert verify_password("", hashed) is True
        assert verify_password("not_empty", hashed) is False


# ============================================================
# JWT 令牌测试
# ============================================================

class TestJWT:
    """测试 JWT 签发和验证"""

    def test_create_and_decode(self):
        """签发 → 验证：正常流程"""
        token = create_access_token(subject="test_user")
        result = decode_access_token(token)
        assert result == "test_user"

    def test_different_users_different_tokens(self):
        """不同用户的 token 不同"""
        token1 = create_access_token(subject="user_a")
        token2 = create_access_token(subject="user_b")
        assert token1 != token2

    def test_tampered_token_fails(self):
        """篡改后的 token 验证失败"""
        token = create_access_token(subject="admin")
        # 修改 token 中间一个字符
        tampered = token[:-5] + "XXXXX"
        result = decode_access_token(tampered)
        assert result is None  # 篡改 → 签名验证失败

    def test_expired_token_fails(self):
        """过期 token 验证失败"""
        from jose import jwt
        from app.core.config import settings

        # 手动签发一个已经过期的 token
        payload = {
            "sub": "test_user",
            "exp": datetime.now(timezone.utc) - timedelta(minutes=10),  # 10 分钟前就过期了
        }
        expired_token = jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)

        result = decode_access_token(expired_token)
        assert result is None  # 过期 → 返回 None

    def test_invalid_format_returns_none(self):
        """格式错误的 token 返回 None"""
        assert decode_access_token("not_a_jwt") is None
        assert decode_access_token("") is None
        assert decode_access_token("a.b.c") is None
