"""认证与权限依赖：解析登录态、校验角色。"""

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from .database import get_db
from .enums import Role
from .models import User
from .security import decode_access_token

# auto_error=False，缺头时自己抛中文 401，而不是框架默认的英文提示
bearer_scheme = HTTPBearer(auto_error=False, description="Bearer Token")


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """从 Authorization 头解析当前登录用户。"""
    if credentials is None:
        raise HTTPException(status_code=401, detail="未登录或登录已过期，请重新登录")
    try:
        payload = decode_access_token(credentials.credentials)
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="登录状态无效，请重新登录")
    user = db.scalar(select(User).where(User.username == payload.get("sub", "")))
    if user is None:
        raise HTTPException(status_code=401, detail="账号不存在，请重新登录")
    if user.status != "active":
        raise HTTPException(status_code=403, detail="账号已被禁用，请联系管理员")
    return user


def require_roles(*roles: Role):
    """生成角色校验依赖：不在允许列表内返回 403。"""

    allowed = {r.value for r in roles}

    def checker(user: User = Depends(get_current_user)) -> User:
        if user.role not in allowed:
            raise HTTPException(status_code=403, detail="权限不足，无法执行该操作")
        return user

    return checker


# 常用角色组合
RequireRoot = require_roles(Role.root)
RequireWriter = require_roles(Role.root, Role.teacher, Role.monitor)
RequireDeleter = require_roles(Role.root, Role.teacher)
