"""学生管理接口：列表/详情/新增/更新/删除。"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import RequireDeleter, RequireWriter, get_current_user
from ..enums import Gender, StudentStatus
from ..models import Attendance, Score, Student, User
from ..schemas import (
    AttendanceBrief,
    DeleteResult,
    ScoreBrief,
    StudentCreate,
    StudentDetail,
    StudentList,
    StudentOut,
    StudentUpdate,
    to_orm_data,
)

router = APIRouter(prefix="/students", tags=["学生管理"], dependencies=[Depends(get_current_user)])


@router.get("", response_model=StudentList, summary="学生列表")
def list_students(
    q: str = Query("", description="学号或姓名关键字"),
    gender: Gender | None = None,
    status: StudentStatus | None = None,
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(10, ge=1, le=100, description="每页条数"),
    db: Session = Depends(get_db),
):
    conditions = []
    if q:
        like = f"%{q}%"
        conditions.append(or_(Student.student_id.like(like), Student.name.like(like)))
    if gender:
        conditions.append(Student.gender == gender.value)
    if status:
        conditions.append(Student.status == status.value)
    total = db.scalar(select(func.count(Student.id)).where(*conditions)) or 0
    stmt = (
        select(Student)
        .where(*conditions)
        .order_by(Student.student_id)
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    students = db.scalars(stmt).all()
    return StudentList(
        items=[StudentOut.model_validate(s) for s in students],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{student_id}", response_model=StudentDetail, summary="学生详情")
def get_student(student_id: int, db: Session = Depends(get_db)):
    student = db.get(Student, student_id)
    if not student:
        raise HTTPException(status_code=404, detail="学生不存在")
    scores = db.scalars(
        select(Score)
        .where(Score.student_id == student_id)
        .order_by(Score.semester.desc(), Score.course_name)
    ).all()
    attendances = db.scalars(
        select(Attendance)
        .where(Attendance.student_id == student_id)
        .order_by(Attendance.date.desc())
        .limit(10)
    ).all()
    return StudentDetail(
        **StudentOut.model_validate(student).model_dump(),
        scores=[ScoreBrief.model_validate(s) for s in scores],
        attendances=[AttendanceBrief.model_validate(a) for a in attendances],
    )


@router.post("", response_model=StudentOut, status_code=201, summary="新增学生")
def create_student(payload: StudentCreate, db: Session = Depends(get_db), _: User = Depends(RequireWriter)):
    data = to_orm_data(payload)
    data["email"] = data.get("email") or ""
    student = Student(**data)
    db.add(student)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="学号已存在")
    db.refresh(student)
    return student


@router.put("/{student_id}", response_model=StudentOut, summary="更新学生")
def update_student(
    student_id: int, payload: StudentUpdate, db: Session = Depends(get_db), _: User = Depends(RequireWriter)
):
    student = db.get(Student, student_id)
    if not student:
        raise HTTPException(status_code=404, detail="学生不存在")
    data = to_orm_data(payload)
    for key, value in data.items():
        setattr(student, key, value)
    student.email = data.get("email") or ""
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="学号已存在")
    db.refresh(student)
    return student


@router.delete("/{student_id}", response_model=DeleteResult, summary="删除学生")
def delete_student(student_id: int, db: Session = Depends(get_db), _: User = Depends(RequireDeleter)):
    student = db.get(Student, student_id)
    if not student:
        raise HTTPException(status_code=404, detail="学生不存在")
    scores_deleted = db.scalar(select(func.count(Score.id)).where(Score.student_id == student_id)) or 0
    attendances_deleted = (
        db.scalar(select(func.count(Attendance.id)).where(Attendance.student_id == student_id)) or 0
    )
    db.delete(student)
    db.commit()
    return DeleteResult(
        detail=f"删除成功，同时删除 {scores_deleted} 条成绩、{attendances_deleted} 条考勤",
        scores_deleted=scores_deleted,
        attendances_deleted=attendances_deleted,
    )
