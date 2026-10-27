"""成绩管理接口：列表/统计/新增/更新/删除。"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from ..database import get_db
from ..deps import RequireDeleter, RequireWriter, get_current_user
from ..models import Score, Student, User
from ..schemas import (
    ScoreCreate,
    ScoreList,
    ScoreOut,
    ScoreStats,
    ScoreUpdate,
    to_orm_data,
)

router = APIRouter(prefix="/scores", tags=["成绩管理"], dependencies=[Depends(get_current_user)])


def _score_conditions(student_id: int | None, course_name: str, semester: str):
    conditions = []
    if student_id:
        conditions.append(Score.student_id == student_id)
    if course_name:
        conditions.append(Score.course_name == course_name)
    if semester:
        conditions.append(Score.semester == semester)
    return conditions


def _to_out(score: Score) -> ScoreOut:
    return ScoreOut(
        id=score.id,
        student_id=score.student_id,
        student_no=score.student.student_id,
        student_name=score.student.name,
        course_name=score.course_name,
        semester=score.semester,
        score=score.score,
        exam_type=score.exam_type,
        created_at=score.created_at,
    )


@router.get("/stats", response_model=ScoreStats, summary="成绩统计")
def score_stats(
    student_id: int | None = None,
    course_name: str = "",
    semester: str = "",
    db: Session = Depends(get_db),
):
    conditions = _score_conditions(student_id, course_name, semester)
    row = db.execute(
        select(func.avg(Score.score), func.max(Score.score), func.min(Score.score), func.count(Score.id)).where(
            *conditions
        )
    ).one()
    avg, max_score, min_score, count = row
    return ScoreStats(
        avg=round(float(avg or 0), 1),
        max=round(float(max_score or 0), 1),
        min=round(float(min_score or 0), 1),
        count=count or 0,
    )


@router.get("", response_model=ScoreList, summary="成绩列表")
def list_scores(
    student_id: int | None = None,
    course_name: str = "",
    semester: str = "",
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(10, ge=1, le=100, description="每页条数"),
    db: Session = Depends(get_db),
):
    conditions = _score_conditions(student_id, course_name, semester)
    total = db.scalar(select(func.count(Score.id)).where(*conditions)) or 0
    stmt = (
        select(Score)
        .options(joinedload(Score.student))
        .where(*conditions)
        .order_by(Score.semester.desc(), Score.course_name)
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    scores = db.scalars(stmt).unique().all()
    return ScoreList(
        items=[_to_out(s) for s in scores],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post("", response_model=ScoreOut, status_code=201, summary="录入成绩")
def create_score(payload: ScoreCreate, db: Session = Depends(get_db), _: User = Depends(RequireWriter)):
    if not db.get(Student, payload.student_id):
        raise HTTPException(status_code=404, detail="学生不存在")
    score = Score(**to_orm_data(payload))
    db.add(score)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="该学生本课程本学期的成绩已存在")
    db.refresh(score)
    return _to_out(score)


@router.put("/{score_id}", response_model=ScoreOut, summary="更新成绩")
def update_score(
    score_id: int, payload: ScoreUpdate, db: Session = Depends(get_db), _: User = Depends(RequireWriter)
):
    score = db.get(Score, score_id)
    if not score:
        raise HTTPException(status_code=404, detail="成绩记录不存在")
    for key, value in to_orm_data(payload).items():
        setattr(score, key, value)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="该学生本课程本学期的成绩已存在")
    db.refresh(score)
    return _to_out(score)


@router.delete("/{score_id}", summary="删除成绩")
def delete_score(score_id: int, db: Session = Depends(get_db), _: User = Depends(RequireDeleter)):
    score = db.get(Score, score_id)
    if not score:
        raise HTTPException(status_code=404, detail="成绩记录不存在")
    db.delete(score)
    db.commit()
    return {"detail": "删除成功"}
