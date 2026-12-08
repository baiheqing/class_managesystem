"""四张业务表 + 用户表的 SQLAlchemy 2.x 模型，字段与说明文档第 5 节一致。

默认值统一同时给 default（ORM 层）与 server_default（DDL 层），
保证走接口与直接写 SQL 两种方式都有相同的默认值。
"""

from datetime import date, datetime

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


class Student(Base):
    __tablename__ = "students"
    __table_args__ = (CheckConstraint("gender IN ('male', 'female')", name="ck_student_gender"),)

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    student_id: Mapped[str] = mapped_column(String(20), unique=True, index=True, comment="学号")
    name: Mapped[str] = mapped_column(String(50), comment="姓名")
    gender: Mapped[str] = mapped_column(String(2), comment="性别 male/female")
    class_name: Mapped[str] = mapped_column(
        String(50), default="计算机2401", server_default="计算机2401", comment="班级"
    )
    phone: Mapped[str] = mapped_column(String(20), default="", server_default="", comment="联系电话")
    email: Mapped[str] = mapped_column(String(254), default="", server_default="", comment="电子邮箱")
    dormitory: Mapped[str] = mapped_column(String(20), default="", server_default="", comment="宿舍号")
    enrollment_date: Mapped[date] = mapped_column(Date, comment="入学日期")
    status: Mapped[str] = mapped_column(String(10), default="active", server_default="active", comment="学籍状态")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), comment="创建时间")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now(), comment="更新时间"
    )

    scores: Mapped[list["Score"]] = relationship(back_populates="student", cascade="all, delete-orphan")
    attendances: Mapped[list["Attendance"]] = relationship(back_populates="student", cascade="all, delete-orphan")


class Score(Base):
    __tablename__ = "scores"
    __table_args__ = (
        UniqueConstraint("student_id", "course_name", "semester", name="uq_score_student_course_semester"),
        Index("ix_score_semester_course", "semester", "course_name"),
        # 分数区间在数据库层再兜一次，防止绕过接口直接写库写坏数据
        CheckConstraint("score >= 0 AND score <= 100", name="ck_score_range"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    student_id: Mapped[int] = mapped_column(
        ForeignKey("students.id", ondelete="CASCADE"), index=True, comment="学生"
    )
    course_name: Mapped[str] = mapped_column(String(50), comment="课程名称")
    semester: Mapped[str] = mapped_column(String(20), index=True, comment="学期")
    score: Mapped[float] = mapped_column(Numeric(5, 2), comment="分数")
    exam_type: Mapped[str] = mapped_column(String(10), default="exam", server_default="exam", comment="考试/考查")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), comment="创建时间")

    student: Mapped["Student"] = relationship(back_populates="scores")


class Attendance(Base):
    __tablename__ = "attendances"
    __table_args__ = (UniqueConstraint("student_id", "date", name="uq_attendance_student_date"),)

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    student_id: Mapped[int] = mapped_column(
        ForeignKey("students.id", ondelete="CASCADE"), index=True, comment="学生"
    )
    date: Mapped[date] = mapped_column(Date, index=True, comment="考勤日期")
    status: Mapped[str] = mapped_column(String(10), comment="考勤状态")
    remark: Mapped[str] = mapped_column(String(200), default="", server_default="", comment="备注")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), comment="创建时间")

    student: Mapped["Student"] = relationship(back_populates="attendances")


class Activity(Base):
    __tablename__ = "activities"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(100), comment="活动标题")
    category: Mapped[str] = mapped_column(String(20), comment="活动类型")
    date: Mapped[date] = mapped_column(Date, index=True, comment="活动日期")
    location: Mapped[str] = mapped_column(String(100), default="", server_default="", comment="地点")
    organizer: Mapped[str] = mapped_column(String(50), default="", server_default="", comment="负责人")
    status: Mapped[str] = mapped_column(String(10), default="planned", server_default="planned", comment="状态")
    description: Mapped[str] = mapped_column(Text, default="", server_default="", comment="活动描述")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), comment="创建时间")


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, index=True, comment="登录名")
    password_hash: Mapped[str] = mapped_column(String(255), comment="密码哈希")
    role: Mapped[str] = mapped_column(
        String(10), default="student", server_default="student", comment="角色 root/teacher/monitor/student"
    )
    real_name: Mapped[str] = mapped_column(String(50), default="", server_default="", comment="姓名")
    status: Mapped[str] = mapped_column(
        String(10), default="active", server_default="active", comment="账号状态 active/disabled"
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), comment="创建时间")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now(), comment="更新时间"
    )
