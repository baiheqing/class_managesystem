"""种子数据脚本：python -m app.seed

按说明文档第 7 节阶段三要求，采用删库重建策略：清空四张表后重新灌入演示数据。
脚本可重复执行，重复运行不会产生重复记录。

数据规模：
- 30 名学生，学号 20240101 至 20240130
- 每人 5 门课程 × 连续两个学期，共 300 条成绩
- 近 30 天考勤，仅工作日，约九成出勤，其余随机迟到/请假/缺勤
- 10 条班级活动，日期分布近 6 个月，覆盖全部类型与状态
"""

import random
from datetime import date, timedelta

from sqlalchemy import func, select

from .database import Base, SessionLocal, engine
from .models import Activity, Attendance, Score, Student, User
from .security import hash_password

# 固定随机种子，保证每次灌入的数据一致，便于课堂演示与验收对账
RNG = random.Random(20240901)

STUDENT_COUNT = 30
STUDENT_NO_START = 20240101

# 四个角色的演示账号，密码统一带 @123456 后缀，便于课堂演示时登录
DEMO_USERS = [
    ("root", "Root@123456", "root", "系统管理员"),
    ("teacher", "Teacher@123456", "teacher", "王老师"),
    ("monitor", "Monitor@123456", "monitor", "张伟"),
    ("student", "Student@123456", "student", "李思涵"),
]

CLASS_NAME = "计算机2401"
ENROLLMENT_DATE = date(2024, 9, 1)

COURSES = ["高等数学", "线性代数", "大学英语", "数据结构", "计算机组成原理"]
# 考试课与考查课分开，让 exam_type 字段在筛选时都有数据
EXAM_COURSES = {"高等数学", "线性代数", "数据结构", "计算机组成原理"}
SEMESTERS = ["2024-2025-1", "2024-2025-2"]

ATTENDANCE_DAYS = 30
PRESENT_RATE = 0.9
# 成绩按正态分布生成：均值 76、标准差 9，再夹到 [40, 99]。
# 下限压到 40，是为了让「60 以下」这个分段在演示时也有真实样本
SCORE_MIN = 40.0
SCORE_MAX = 99.0
ABILITY_MEAN = 76.0
ABILITY_SD = 9.0

# 30 名学生的姓名与性别，学号按顺序生成
STUDENT_ROSTER = [
    ("张伟", "male"), ("李思涵", "female"), ("王俊杰", "male"), ("刘雨欣", "female"),
    ("陈志强", "male"), ("赵晓萌", "female"), ("孙浩然", "male"), ("周佳怡", "female"),
    ("吴子墨", "male"), ("郑欣悦", "female"), ("冯天佑", "male"), ("褚雪宁", "female"),
    ("卫国安", "male"), ("蒋梦琪", "female"), ("沈从周", "male"), ("韩静怡", "female"),
    ("杨启铭", "male"), ("朱婉清", "female"), ("秦远航", "male"), ("尤悦然", "female"),
    ("许博文", "male"), ("何芷若", "female"), ("吕承宇", "male"), ("施语桐", "female"),
    ("张明轩", "male"), ("孔舒瑶", "female"), ("曹景行", "male"), ("严若曦", "female"),
    ("华霆锋", "male"), ("金子萱", "female"),
]

# 学籍状态：多数在读，少量休学与毕业，让状态筛选和图卡都有区分度
STATUS_PLAN = ["active"] * 27 + ["suspended"] * 2 + ["graduated"] * 1

# 非出勤状态的备注文案，按状态取用
ATTENDANCE_REMARKS = {
    "late": ["迟到 10 分钟", "迟到 20 分钟", "早读迟到"],
    "leave": ["病假", "事假", "家中急事请假"],
    "absent": ["无故缺勤", "未请假未到课"],
}


def _reset_database() -> None:
    """删库重建：先删表再建表，保证脚本可重复执行。"""
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)


def _build_students() -> list[Student]:
    students = []
    for index, (name, gender) in enumerate(STUDENT_ROSTER):
        serial = STUDENT_NO_START + index
        students.append(
            Student(
                student_id=str(serial),
                name=name,
                gender=gender,
                class_name=CLASS_NAME,
                phone=f"138{RNG.randint(10000000, 99999999)}",
                email=f"stu{serial}@example.com",
                dormitory=f"{chr(ord('A') + index // 12)}-{index % 12 * 10 + 101}",
                enrollment_date=ENROLLMENT_DATE,
                status=STATUS_PLAN[index],
            )
        )
    return students


def _build_scores(students: list[Student]) -> list[Score]:
    scores = []
    for student in students:
        # 每个学生一个基础能力值（正态分布，均值约 76），让成绩有层次而不是纯随机噪声；
        # 尾部自然会落出一小撮不及格样本，让「60 以下」分段在看板上也有数据
        ability = RNG.gauss(ABILITY_MEAN, ABILITY_SD)
        for semester in SEMESTERS:
            semester_bias = RNG.gauss(0, 1.5)
            for course in COURSES:
                value = ability + semester_bias + RNG.gauss(0, 4)
                scores.append(
                    Score(
                        student=student,
                        course_name=course,
                        semester=semester,
                        score=round(min(SCORE_MAX, max(SCORE_MIN, value)), 1),
                        exam_type="exam" if course in EXAM_COURSES else "assessment",
                    )
                )
    return scores


def _weekdays(start: date, end: date) -> list[date]:
    """取闭区间内的工作日（周一至周五）。"""
    days = []
    cursor = start
    while cursor <= end:
        if cursor.weekday() < 5:
            days.append(cursor)
        cursor += timedelta(days=1)
    return days


def _build_attendances(students: list[Student], today: date) -> list[Attendance]:
    attendances = []
    for day in _weekdays(today - timedelta(days=ATTENDANCE_DAYS - 1), today):
        for student in students:
            roll = RNG.random()
            if roll < PRESENT_RATE:
                status, remark = "present", ""
            else:
                # 剩余额度按迟到、请假、缺勤分摊
                rest = (roll - PRESENT_RATE) / (1 - PRESENT_RATE)
                if rest < 0.45:
                    status = "late"
                elif rest < 0.75:
                    status = "leave"
                else:
                    status = "absent"
                remark = RNG.choice(ATTENDANCE_REMARKS[status])
            attendances.append(Attendance(student=student, date=day, status=status, remark=remark))
    return attendances


# 10 条班级活动，offset_days 为相对今天的天数，负数表示过去
ACTIVITY_PLAN = [
    {"title": "新学期班会", "category": "meeting", "offset_days": -167, "location": "教三-201", "organizer": "班主任", "status": "done",
     "description": "总结上学期学习情况，布置本学期班级工作安排。"},
    {"title": "志愿服务：图书馆整理", "category": "volunteer", "offset_days": -149, "location": "校图书馆", "organizer": "学习委员", "status": "done",
     "description": "组织同学协助图书馆完成书籍归类与架面整理。"},
    {"title": "程序设计校赛选拔", "category": "contest", "offset_days": -131, "location": "实验楼-机房3", "organizer": "专业课代表", "status": "done",
     "description": "面向全系选拔参加学校程序设计竞赛的队员。"},
    {"title": "春季运动会选拔", "category": "sports", "offset_days": -113, "location": "东校区体育场", "organizer": "体育委员", "status": "done",
     "description": "组织百米、跳远、接力等项目的班级选拔赛。"},
    {"title": "团组织生活", "category": "league", "offset_days": -95, "location": "教三-105", "organizer": "团支书", "status": "done",
     "description": "围绕青年责任与专业学习开展主题团课。"},
    {"title": "期中教学质量座谈", "category": "meeting", "offset_days": -77, "location": "学院会议室", "organizer": "学习委员", "status": "done",
     "description": "收集同学对课程进度与作业量的反馈并汇总给任课教师。"},
    {"title": "社区义务维修", "category": "volunteer", "offset_days": -59, "location": "幸福里社区", "organizer": "生活委员", "status": "cancelled",
     "description": "原定为社区居民提供电脑清灰与系统维护，因降雨改期取消。"},
    {"title": "班级篮球友谊赛", "category": "sports", "offset_days": -41, "location": "东校区篮球场", "organizer": "体育委员", "status": "done",
     "description": "与邻班进行五人制友谊赛，赛后统一合影。"},
    {"title": "学风建设阶段性总结", "category": "league", "offset_days": -23, "location": "教三-201", "organizer": "团支书", "status": "ongoing",
     "description": "梳理近两个月出勤与作业情况，形成班级学风报告。"},
    {"title": "期末复习互助小组启动", "category": "meeting", "offset_days": 12, "location": "图书馆研讨间", "organizer": "学习委员", "status": "planned",
     "description": "按课程分组开展期末复习互助，每周固定两次集中答疑。"},
]


def _build_activities(today: date) -> list[Activity]:
    activities = []
    for plan in ACTIVITY_PLAN:
        activities.append(
            Activity(
                title=plan["title"],
                category=plan["category"],
                date=today + timedelta(days=plan["offset_days"]),
                location=plan["location"],
                organizer=plan["organizer"],
                status=plan["status"],
                description=plan["description"],
            )
        )
    return activities


def _build_users() -> list[User]:
    users = []
    for username, password, role, real_name in DEMO_USERS:
        users.append(
            User(
                username=username,
                password_hash=hash_password(password),
                role=role,
                real_name=real_name,
                status="active",
            )
        )
    return users


def _report(db) -> None:
    """打印各类数据条数，便于与看板数字对账。"""
    rows = [
        ("用户", db.scalar(select(func.count(User.id)))),
        ("学生", db.scalar(select(func.count(Student.id)))),
        ("成绩", db.scalar(select(func.count(Score.id)))),
        ("考勤", db.scalar(select(func.count(Attendance.id)))),
        ("活动", db.scalar(select(func.count(Activity.id)))),
    ]
    print("\n种子数据灌入完成：")
    for label, count in rows:
        print(f"  {label:<4}{count:>6} 条")
    print("  平均分  %.1f" % (db.scalar(select(func.avg(Score.score))) or 0))
    print("  演示账号 " + "、".join(u[0] for u in DEMO_USERS))


def seed() -> None:
    """删库重建并灌入演示数据。"""
    _reset_database()

    today = date.today()
    students = _build_students()
    users = _build_users()
    scores = _build_scores(students)
    attendances = _build_attendances(students, today)
    activities = _build_activities(today)

    with SessionLocal() as db:
        db.add_all(students)
        db.add_all(users)
        db.commit()
        # 学生提交后拿到主键，成绩与考勤通过关系关联，需再提交一次落库
        db.add_all(scores)
        db.add_all(attendances)
        db.add_all(activities)
        db.commit()
        _report(db)


if __name__ == "__main__":
    seed()
