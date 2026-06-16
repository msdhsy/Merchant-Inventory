"""安全模块 — 密码哈希 + JWT 令牌"""
from datetime import datetime, timedelta, timezone
from jose import jwt, JWTError
from passlib.context import CryptContext

from app.core.config import settings

# ============================================================
# 密码哈希（bcrypt）
# ============================================================
# CryptContext 会自动处理：加盐、哈希算法选择、版本兼容
# 存密码 → hash_password("123456")  → 得到一串哈希值
# 验密码 → verify_password("123456", 哈希值) → True/False

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    """将明文密码转为 bcrypt 哈希（bcrypt 限制 72 字节，超出需截断）"""
    # bcrypt 底层限制密码最长 72 字节，超出会报错
    # 用 [:72] 截断到安全长度
    return pwd_context.hash(password[:72])


def verify_password(plain: str, hashed: str) -> bool:
    """验证明文密码是否匹配哈希"""
    return pwd_context.verify(plain[:72], hashed)


# ============================================================
# JWT 令牌（签发 / 验证）
# ============================================================
# JWT = 一段加密签名的 JSON，包含 payload（用户信息）+ 过期时间
# 流程：登录成功 → 签发 token → 前端保存 → 每次请求带上 token → 后端验证

def create_access_token(subject: str) -> str:
    """
    签发 JWT access token。
    
    subject: 通常放 username 或 user_id
    返回: 加密签名的 JWT 字符串
    """
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.JWT_EXPIRE_MINUTES)
    payload = {
        "sub": subject,          # 主体（用户名）
        "exp": expire,           # 过期时间
    }
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)


def decode_access_token(token: str) -> str | None:
    """
    验证并解析 JWT token。
    
    返回: payload 中的 subject（用户名），失败返回 None
    """
    try:
        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
        return payload.get("sub")
    except JWTError:
        # token 过期、签名错误、格式错误 → 统一返回 None
        return None
