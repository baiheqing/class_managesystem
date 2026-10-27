"""认证接口：登录、注册、当前用户信息。"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user
from ..models import User
from ..schemas import LoginIn, RegisterIn, TokenOut, UserOut
from ..security import create_access_token, hash_password, verify_password

router = APIRouter(prefix="/auth", tags=["认证"])


@router.post("/login", response_model=TokenOut, summary="登录")
def login(payload: LoginIn, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.username == payload.username))
    # 用户名不存在与密码错误返回同一文案，避免暴露账号是否存在
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="用户名或密码错误")
    if user.status != "active":
        raise HTTPException(status_code=403, detail="账号已被禁用，请联系管理员")
    token = create_access_token(user.username, user.role)
    return TokenOut(access_token=token, user=UserOut.model_validate(user))


@router.post("/register", response_model=TokenOut, summary="注册")
def register(payload: RegisterIn, db: Session = Depends(get_db)):
    # 自助注册一律给最低权限的 student 角色，提升角色需由 root 在用户管理里操作
    user = User(
        username=payload.username,
        password_hash=hash_password(payload.password),
        role="student",
        real_name=payload.real_name,
        status="active",
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="登录名已被占用")
    db.refresh(user)
    token = create_access_token(user.username, user.role)
    return TokenOut(access_token=token, user=UserOut.model_validate(user))


@router.get("/me", response_model=UserOut, summary="当前登录用户")
def read_me(user: User = Depends(get_current_user)):
    return user
