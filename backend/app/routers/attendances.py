"""考勤管理接口：列表/新增/更新/删除。"""

from datetime import date
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from ..database import get_db
from ..deps import RequireDeleter, RequireWriter, get_current_user
from ..enums import AttendanceStatus
from ..models import Attendance, Student, User
from ..schemas import (
    AttendanceCreate,
    AttendanceList,
    AttendanceOut,
    AttendanceUpdate,
    to_orm_data,
)

router = APIRouter(prefix="/attendances", tags=["考勤管理"], dependencies=[Depends(get_current_user)])


def _attendance_conditions(student_id: int | None, status, date_from: date | None, date_to: date | None):
    conditions = []
    if student_id:
        conditions.append(Attendance.student_id == student_id)
    if status:
        conditions.append(Attendance.status == status.value)
    if date_from:
        conditions.append(Attendance.date >= date_from)
    if date_to:
        conditions.append(Attendance.date <= date_to)
    return conditions


def _to_out(attendance: Attendance) -> AttendanceOut:
    return AttendanceOut(
        id=attendance.id,
        student_id=attendance.student_id,
        student_no=attendance.student.student_id,
        student_name=attendance.student.name,
        date=attendance.date,
        status=attendance.status,
        remark=attendance.remark,
        created_at=attendance.created_at,
    )


@router.get("", response_model=AttendanceList, summary="考勤列表")
def list_attendances(
    student_id: int | None = None,
    status: AttendanceStatus | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(10, ge=1, le=100, description="每页条数"),
    db: Session = Depends(get_db),
):
    conditions = _attendance_conditions(student_id, status, date_from, date_to)
    total = db.scalar(select(func.count(Attendance.id)).where(*conditions)) or 0
    stmt = (
        select(Attendance)
        .options(joinedload(Attendance.student))
        .where(*conditions)
        .order_by(Attendance.date.desc(), Attendance.student_id)
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    attendances = db.scalars(stmt).unique().all()
    return AttendanceList(
        items=[_to_out(a) for a in attendances],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post("", response_model=AttendanceOut, status_code=201, summary="登记考勤")
def create_attendance(
    payload: AttendanceCreate, db: Session = Depends(get_db), _: User = Depends(RequireWriter)
):
    if not db.get(Student, payload.student_id):
        raise HTTPException(status_code=404, detail="学生不存在")
    attendance = Attendance(**to_orm_data(payload))
    db.add(attendance)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="该学生当日考勤已存在")
    db.refresh(attendance)
    return _to_out(attendance)


@router.put("/{attendance_id}", response_model=AttendanceOut, summary="更新考勤")
def update_attendance(
    attendance_id: int, payload: AttendanceUpdate, db: Session = Depends(get_db), _: User = Depends(RequireWriter)
):
    attendance = db.get(Attendance, attendance_id)
    if not attendance:
        raise HTTPException(status_code=404, detail="考勤记录不存在")
    for key, value in to_orm_data(payload).items():
        setattr(attendance, key, value)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="该学生当日考勤已存在")
    db.refresh(attendance)
    return _to_out(attendance)


@router.delete("/{attendance_id}", summary="删除考勤")
def delete_attendance(attendance_id: int, db: Session = Depends(get_db), _: User = Depends(RequireDeleter)):
    attendance = db.get(Attendance, attendance_id)
    if not attendance:
        raise HTTPException(status_code=404, detail="考勤记录不存在")
    db.delete(attendance)
    db.commit()
    return {"detail": "删除成功"}
