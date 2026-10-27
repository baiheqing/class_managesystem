"""班级活动接口：列表/新增/更新/删除。"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import RequireDeleter, RequireWriter, get_current_user
from ..enums import ActivityCategory, ActivityStatus
from ..models import Activity, User
from ..schemas import ActivityCreate, ActivityList, ActivityOut, ActivityUpdate, to_orm_data

router = APIRouter(prefix="/activities", tags=["班级活动"], dependencies=[Depends(get_current_user)])


@router.get("", response_model=ActivityList, summary="活动列表")
def list_activities(
    q: str = Query("", description="标题关键字"),
    category: ActivityCategory | None = None,
    status: ActivityStatus | None = None,
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(10, ge=1, le=100, description="每页条数"),
    db: Session = Depends(get_db),
):
    conditions = []
    if q:
        conditions.append(Activity.title.like(f"%{q}%"))
    if category:
        conditions.append(Activity.category == category.value)
    if status:
        conditions.append(Activity.status == status.value)
    total = db.scalar(select(func.count(Activity.id)).where(*conditions)) or 0
    stmt = (
        select(Activity)
        .where(*conditions)
        .order_by(Activity.date.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    activities = db.scalars(stmt).all()
    return ActivityList(
        items=[ActivityOut.model_validate(a) for a in activities],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post("", response_model=ActivityOut, status_code=201, summary="新增活动")
def create_activity(payload: ActivityCreate, db: Session = Depends(get_db), _: User = Depends(RequireWriter)):
    activity = Activity(**to_orm_data(payload))
    db.add(activity)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="数据冲突，请检查输入")
    db.refresh(activity)
    return activity


@router.put("/{activity_id}", response_model=ActivityOut, summary="更新活动")
def update_activity(
    activity_id: int, payload: ActivityUpdate, db: Session = Depends(get_db), _: User = Depends(RequireWriter)
):
    activity = db.get(Activity, activity_id)
    if not activity:
        raise HTTPException(status_code=404, detail="活动不存在")
    for key, value in to_orm_data(payload).items():
        setattr(activity, key, value)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="数据冲突，请检查输入")
    db.refresh(activity)
    return activity


@router.delete("/{activity_id}", summary="删除活动")
def delete_activity(activity_id: int, db: Session = Depends(get_db), _: User = Depends(RequireDeleter)):
    activity = db.get(Activity, activity_id)
    if not activity:
        raise HTTPException(status_code=404, detail="活动不存在")
    db.delete(activity)
    db.commit()
    return {"detail": "删除成功"}
