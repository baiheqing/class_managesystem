"""阶段二联调辅助：通过 API 写入少量演示数据（阶段三由 app/seed.py 取代）。

用法：服务启动后执行 python scripts/dev_demo_data.py
"""

import json
import urllib.error
import urllib.request

BASE = "http://127.0.0.1:8000/api"

STUDENTS = [
    {
        "student_id": "20240101",
        "name": "张伟",
        "gender": "male",
        "phone": "13800000001",
        "email": "zhangwei@example.com",
        "dormitory": "A-101",
        "enrollment_date": "2024-09-01",
    },
    {
        "student_id": "20240102",
        "name": "李思涵",
        "gender": "female",
        "phone": "13800000002",
        "email": "lisihan@example.com",
        "dormitory": "A-102",
        "enrollment_date": "2024-09-01",
    },
    {
        "student_id": "20240103",
        "name": "王俊杰",
        "gender": "male",
        "phone": "13800000003",
        "email": "wangjunjie@example.com",
        "dormitory": "A-103",
        "enrollment_date": "2024-09-01",
    },
]

COURSES = ["高等数学", "线性代数", "大学英语"]
SEMESTERS = ["2024-2025-1", "2024-2025-2"]


def post(path, payload):
    req = urllib.request.Request(
        BASE + path,
        data=json.dumps(payload).encode(),
        method="POST",
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        print(f"跳过 {path}：{e.read().decode()}")
        return None


def main():
    student_ids = []
    for student in STUDENTS:
        created = post("/students", student)
        if created:
            student_ids.append(created["id"])

    for sid in student_ids:
        for semester in SEMESTERS:
            for i, course in enumerate(COURSES):
                post(
                    "/scores",
                    {
                        "student_id": sid,
                        "course_name": course,
                        "semester": semester,
                        "score": 70 + i * 5 + (sid % 5),
                        "exam_type": "exam",
                    },
                )
        post("/attendances", {"student_id": sid, "date": "2026-10-26", "status": "present"})
        post(
            "/attendances",
            {"student_id": sid, "date": "2026-10-27", "status": "late", "remark": "公交延误"},
        )

    post(
        "/activities",
        {
            "title": "阶段二联调演示班会",
            "category": "meeting",
            "date": "2026-10-20",
            "location": "教三-101",
            "organizer": "张伟",
            "status": "done",
            "description": "前后端联调演示数据。",
        },
    )
    post(
        "/activities",
        {
            "title": "秋日志愿行",
            "category": "volunteer",
            "date": "2026-09-15",
            "location": "校图书馆",
            "organizer": "李思涵",
            "status": "done",
            "description": "整理阅览室。",
        },
    )
    post(
        "/activities",
        {
            "title": "程序设计竞赛选拔",
            "category": "contest",
            "date": "2026-08-20",
            "location": "实验楼机房",
            "organizer": "王俊杰",
            "status": "done",
            "description": "校赛选拔。",
        },
    )
    print("演示数据写入完成")


if __name__ == "__main__":
    main()
