"""看板数据接口：统计卡片与五张图表的聚合结果。"""

from datetime import date, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user
from ..models import Activity, Attendance, Score, Student
from ..schemas import (
    DashboardCards,
    DashboardStats,
    GenderCount,
    MonthCount,
    RangeCount,
    SemesterAvg,
    StatusCount,
)

router = APIRouter(prefix="/dashboard", tags=["数据看板"], dependencies=[Depends(get_current_user)])

# 成绩分段：名称、下限、上限
SCORE_RANGES = [("60以下", 0, 60), ("60-69", 60, 70), ("70-79", 70, 80), ("80-89", 80, 90), ("90-100", 90, 101)]

ATTENDANCE_STATUSES = ["present", "late", "early_leave", "leave", "absent"]


def _month_key(d: date, delta: int) -> str:
    """相对月份取值，delta 为负表示过去月份。"""
    m = d.month - 1 + delta
    y = d.year + m // 12
    m = m % 12 + 1
    return f"{y:04d}-{m:02d}"


@router.get("/stats", response_model=DashboardStats, summary="看板聚合数据")
def dashboard_stats(db: Session = Depends(get_db)):
    total = db.scalar(select(func.count(Student.id))) or 0
    active = db.scalar(select(func.count(Student.id)).where(Student.status == "active")) or 0
    male = db.scalar(select(func.count(Student.id)).where(Student.gender == "male")) or 0
    female = total - male
    avg_score = db.scalar(select(func.avg(Score.score))) or 0
    activities_total = db.scalar(select(func.count(Activity.id))) or 0

    # 本周出勤率（周一为起点）
    today = date.today()
    week_start = today - timedelta(days=today.weekday())
    week_statuses = db.scalars(select(Attendance.status).where(Attendance.date >= week_start)).all()
    week_rate = 0.0
    if week_statuses:
        week_rate = round(sum(1 for s in week_statuses if s == "present") / len(week_statuses), 2)

    # 成绩分布
    values = [float(v) for v in db.scalars(select(Score.score)).all()]
    score_distribution = [
        RangeCount(range=name, count=sum(1 for v in values if low <= v < high))
        for name, low, high in SCORE_RANGES
    ]

    # 各学期平均分
    semester_avg = [
        SemesterAvg(semester=sem, avg=round(float(avg), 1))
        for sem, avg in db.execute(
            select(Score.semester, func.avg(Score.score)).group_by(Score.semester).order_by(Score.semester)
        ).all()
    ]

    # 考勤状态占比
    att_counts = dict(
        db.execute(select(Attendance.status, func.count(Attendance.id)).group_by(Attendance.status)).all()
    )
    attendance_ratio = [
        StatusCount(status=s, count=att_counts.get(s, 0))
        for s in ATTENDANCE_STATUSES
        if att_counts.get(s, 0) > 0
    ]

    # 性别比例
    gender_counts = dict(
        db.execute(select(Student.gender, func.count(Student.id)).group_by(Student.gender)).all()
    )
    gender_ratio = [
        GenderCount(gender=g, count=c)
        for g, c in (("male", gender_counts.get("male", 0)), ("female", gender_counts.get("female", 0)))
        if c > 0
    ]

    # 近 6 个月活动数量
    months = [_month_key(today, -i) for i in range(5, -1, -1)]
    act_counts: dict[str, int] = {}
    for activity_date in db.scalars(select(Activity.date)).all():
        key = activity_date.strftime("%Y-%m")
        act_counts[key] = act_counts.get(key, 0) + 1
    activity_monthly = [MonthCount(month=m, count=act_counts.get(m, 0)) for m in months]

    return DashboardStats(
        cards=DashboardCards(
            total=total,
            active=active,
            male=male,
            female=female,
            avg_score=round(float(avg_score), 1),
            week_attendance_rate=week_rate,
            activities_total=activities_total,
        ),
        score_distribution=score_distribution,
        semester_avg=semester_avg,
        attendance_ratio=attendance_ratio,
        gender_ratio=gender_ratio,
        activity_monthly=activity_monthly,
    )
