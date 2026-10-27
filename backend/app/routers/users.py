"""用户管理接口：仅 root 角色可访问。"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import RequireRoot
from ..models import User
from ..schemas import UserCreate, UserList, UserOut, UserUpdate, to_orm_data
from ..security import hash_password

router = APIRouter(prefix="/users", tags=["用户管理"], dependencies=[Depends(RequireRoot)])


@router.get("", response_model=UserList, summary="用户列表")
def list_users(
    q: str = Query("", description="登录名或姓名关键字"),
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(10, ge=1, le=100, description="每页条数"),
    db: Session = Depends(get_db),
):
    conditions = []
    if q:
        like = f"%{q}%"
        conditions.append(or_(User.username.like(like), User.real_name.like(like)))
    total = db.scalar(select(func.count(User.id)).where(*conditions)) or 0
    users = db.scalars(
        select(User).where(*conditions).order_by(User.id).offset((page - 1) * page_size).limit(page_size)
    ).all()
    return UserList(
        items=[UserOut.model_validate(u) for u in users],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post("", response_model=UserOut, status_code=201, summary="新增用户")
def create_user(payload: UserCreate, db: Session = Depends(get_db)):
    user = User(
        username=payload.username,
        password_hash=hash_password(payload.password),
        role=payload.role.value,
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
    return user


@router.put("/{user_id}", response_model=UserOut, summary="更新用户")
def update_user(user_id: int, payload: UserUpdate, db: Session = Depends(get_db)):
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="用户不存在")
    data = to_orm_data(payload)
    password = data.pop("password", "")
    for key, value in data.items():
        setattr(user, key, value)
    if password:
        user.password_hash = hash_password(password)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="登录名已被占用")
    db.refresh(user)
    return user


@router.delete("/{user_id}", summary="删除用户")
def delete_user(user_id: int, db: Session = Depends(get_db), current: User = Depends(RequireRoot)):
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="用户不存在")
    if user.id == current.id:
        raise HTTPException(status_code=400, detail="不能删除当前登录的账号")
    if user.role == "root":
        root_count = db.scalar(select(func.count(User.id)).where(User.role == "root")) or 0
        if root_count <= 1:
            raise HTTPException(status_code=400, detail="系统至少需要保留一个超级管理员")
    db.delete(user)
    db.commit()
    return {"detail": "删除成功"}
