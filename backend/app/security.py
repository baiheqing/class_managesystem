"""密码哈希与 JWT 签发。

密码用标准库 PBKDF2-HMAC-SHA256 加盐哈希，不引入 passlib/bcrypt，
避免 Windows 下 bcrypt 的编译与版本兼容问题；哈希结果自带算法标识与参数，便于日后升级。
"""

import hashlib
import hmac
import os
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any

import jwt

ALGORITHM = "HS256"
_PBKDF2_ALGORITHM = "pbkdf2_sha256"
_PBKDF2_ITERATIONS = 240_000
_SALT_BYTES = 16

# 生产环境必须通过环境变量覆盖；这里的默认值仅用于本地课堂演示
SECRET_KEY = os.getenv("SECRET_KEY", "classms-dev-secret-change-me")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "720"))


def hash_password(password: str) -> str:
    """生成带盐密码哈希，格式：pbkdf2_sha256$迭代次数$盐$哈希值。"""
    salt = secrets.token_bytes(_SALT_BYTES)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, _PBKDF2_ITERATIONS)
    return f"{_PBKDF2_ALGORITHM}${_PBKDF2_ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    """按存储的参数重算哈希并做常量时间比较。"""
    try:
        algorithm, iterations, salt_hex, digest_hex = stored.split("$")
        if algorithm != _PBKDF2_ALGORITHM:
            return False
        digest = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), int(iterations)
        )
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(digest.hex(), digest_hex)


def create_access_token(username: str, role: str) -> str:
    """签发 JWT，载荷带登录名与角色，过期时间默认 12 小时。"""
    now = datetime.now(timezone.utc)
    payload: dict[str, Any] = {
        "sub": username,
        "role": role,
        "iat": now,
        "exp": now + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def decode_access_token(token: str) -> dict[str, Any]:
    """解析并校验 JWT，失败时抛 jwt.PyJWTError。"""
    return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
