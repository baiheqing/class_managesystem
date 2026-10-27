"""Pydantic v2 请求/响应模型，每个资源 Create/Update/Out 三件套。"""

from datetime import date as dt_date, datetime
from decimal import Decimal
from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from .enums import (
    ActivityCategory,
    ActivityStatus,
    AttendanceStatus,
    ExamType,
    Gender,
    Role,
    StudentStatus,
)


class OrmModel(BaseModel):
    """支持直接从 ORM 对象转换的响应模型基类。"""

    model_config = ConfigDict(from_attributes=True)


def to_orm_data(model: BaseModel) -> dict:
    """把 Pydantic 模型转成 ORM 可用的字段字典（枚举取 value）。"""
    return {k: (v.value if isinstance(v, Enum) else v) for k, v in model.model_dump().items()}


# ---------- 学生 ----------
class StudentBase(BaseModel):
    student_id: str = Field(..., max_length=20, description="学号")
    name: str = Field(..., max_length=50, description="姓名")
    gender: Gender
    class_name: str = Field("计算机2401", max_length=50, description="班级")
    phone: str = Field("", max_length=20, description="联系电话")
    email: Optional[EmailStr] = Field(None, max_length=254, description="电子邮箱")
    dormitory: str = Field("", max_length=20, description="宿舍号")
    enrollment_date: dt_date = Field(..., description="入学日期")
    status: StudentStatus = Field(StudentStatus.active, description="学籍状态")

    @field_validator("email", mode="before")
    @classmethod
    def _empty_email_to_none(cls, v):
        # 前端空串表示未填写，统一转为 None 走 EmailStr 校验
        if v == "" or v is None:
            return None
        return v


class StudentCreate(StudentBase):
    pass


class StudentUpdate(StudentBase):
    pass


class StudentOut(OrmModel):
    id: int
    student_id: str
    name: str
    gender: str
    class_name: str
    phone: str
    email: Optional[str] = None
    dormitory: str
    enrollment_date: dt_date
    status: str
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class StudentList(BaseModel):
    items: List[StudentOut]
    total: int
    page: int
    page_size: int


class ScoreBrief(OrmModel):
    id: int
    course_name: str
    semester: str
    score: Decimal
    exam_type: str


class AttendanceBrief(OrmModel):
    id: int
    date: dt_date
    status: str
    remark: str


class StudentDetail(StudentOut):
    scores: List[ScoreBrief] = []
    attendances: List[AttendanceBrief] = []


class DeleteResult(BaseModel):
    detail: str
    scores_deleted: int = 0
    attendances_deleted: int = 0


# ---------- 成绩 ----------
class ScoreBase(BaseModel):
    student_id: int = Field(..., description="学生 ID")
    course_name: str = Field(..., max_length=50, description="课程名称")
    semester: str = Field(..., max_length=20, description="学期")
    score: Decimal = Field(..., ge=0, le=100, description="分数")
    exam_type: ExamType = Field(ExamType.exam, description="考试/考查")


class ScoreCreate(ScoreBase):
    pass


class ScoreUpdate(ScoreBase):
    pass


class ScoreOut(BaseModel):
    id: int
    student_id: int
    student_no: str
    student_name: str
    course_name: str
    semester: str
    score: Decimal
    exam_type: str
    created_at: Optional[datetime] = None


class ScoreList(BaseModel):
    items: List[ScoreOut]
    total: int
    page: int
    page_size: int


class ScoreStats(BaseModel):
    avg: Decimal
    max: Decimal
    min: Decimal
    count: int


# ---------- 考勤 ----------
class AttendanceBase(BaseModel):
    student_id: int = Field(..., description="学生 ID")
    date: dt_date = Field(..., description="考勤日期")
    status: AttendanceStatus = Field(..., description="考勤状态")
    remark: str = Field("", max_length=200, description="备注")


class AttendanceCreate(AttendanceBase):
    pass


class AttendanceUpdate(AttendanceBase):
    pass


class AttendanceOut(BaseModel):
    id: int
    student_id: int
    student_no: str
    student_name: str
    date: dt_date
    status: str
    remark: str
    created_at: Optional[datetime] = None


class AttendanceList(BaseModel):
    items: List[AttendanceOut]
    total: int
    page: int
    page_size: int


# ---------- 班级活动 ----------
class ActivityBase(BaseModel):
    title: str = Field(..., max_length=100, description="活动标题")
    category: ActivityCategory = Field(..., description="活动类型")
    date: dt_date = Field(..., description="活动日期")
    location: str = Field("", max_length=100, description="地点")
    organizer: str = Field("", max_length=50, description="负责人")
    status: ActivityStatus = Field(ActivityStatus.planned, description="状态")
    description: str = Field("", description="活动描述")


class ActivityCreate(ActivityBase):
    pass


class ActivityUpdate(ActivityBase):
    pass


class ActivityOut(OrmModel):
    id: int
    title: str
    category: str
    date: dt_date
    location: str
    organizer: str
    status: str
    description: str
    created_at: Optional[datetime] = None


class ActivityList(BaseModel):
    items: List[ActivityOut]
    total: int
    page: int
    page_size: int


# ---------- 看板 ----------
class DashboardCards(BaseModel):
    total: int
    active: int
    male: int
    female: int
    avg_score: Decimal
    week_attendance_rate: float
    activities_total: int


class RangeCount(BaseModel):
    range: str
    count: int


class SemesterAvg(BaseModel):
    semester: str
    avg: Decimal


class StatusCount(BaseModel):
    status: str
    count: int


class GenderCount(BaseModel):
    gender: str
    count: int


class MonthCount(BaseModel):
    month: str
    count: int


class DashboardStats(BaseModel):
    cards: DashboardCards
    score_distribution: List[RangeCount]
    semester_avg: List[SemesterAvg]
    attendance_ratio: List[StatusCount]
    gender_ratio: List[GenderCount]
    activity_monthly: List[MonthCount]


# ---------- 认证与用户 ----------
class LoginIn(BaseModel):
    username: str = Field(..., min_length=1, max_length=50, description="登录名")
    password: str = Field(..., min_length=1, max_length=128, description="密码")


class RegisterIn(BaseModel):
    username: str = Field(..., min_length=3, max_length=50, description="登录名")
    password: str = Field(..., min_length=6, max_length=128, description="密码")
    real_name: str = Field("", max_length=50, description="姓名")


class UserOut(OrmModel):
    id: int
    username: str
    role: str
    real_name: str
    status: str
    created_at: Optional[datetime] = None


class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=50, description="登录名")
    password: str = Field(..., min_length=6, max_length=128, description="初始密码")
    real_name: str = Field("", max_length=50, description="姓名")
    role: Role = Field(Role.student, description="角色")


class UserUpdate(BaseModel):
    real_name: str = Field("", max_length=50, description="姓名")
    role: Role = Field(Role.student, description="角色")
    status: str = Field("active", pattern="^(active|disabled)$", description="账号状态")
    # 留空表示不修改密码
    password: str = Field("", min_length=0, max_length=128, description="新密码，留空则不修改")


class UserList(BaseModel):
    items: List[UserOut]
    total: int
    page: int
    page_size: int


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut
