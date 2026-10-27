"""字符串枚举：Pydantic 校验使用，数据库中以字符串存储。"""

from enum import Enum


class Gender(str, Enum):
    male = "male"
    female = "female"


class StudentStatus(str, Enum):
    active = "active"
    suspended = "suspended"
    graduated = "graduated"


class ExamType(str, Enum):
    exam = "exam"
    assessment = "assessment"


class AttendanceStatus(str, Enum):
    present = "present"
    late = "late"
    early_leave = "early_leave"
    leave = "leave"
    absent = "absent"


class ActivityCategory(str, Enum):
    meeting = "meeting"
    league = "league"
    volunteer = "volunteer"
    contest = "contest"
    sports = "sports"


class ActivityStatus(str, Enum):
    planned = "planned"
    ongoing = "ongoing"
    done = "done"
    cancelled = "cancelled"


class Role(str, Enum):
    """用户角色，权限从高到低排列。"""

    root = "root"
    teacher = "teacher"
    monitor = "monitor"
    student = "student"
