"""接口冒烟测试：对运行中的服务逐项校验。

用法：先启动 uvicorn（app.main:app --port 8000），再执行
    python scripts/smoke_test.py
"""

import json
import sys
import urllib.error
import urllib.request

BASE = "http://127.0.0.1:8000/api"

passed = 0
failed = 0

# 业务接口需要登录态，main() 里会先登录并写入
TOKEN = None


def call(method, path, payload=None, expect=200):
    """发起请求并按期望状态码记账，返回响应体。"""
    global passed, failed
    data = json.dumps(payload).encode() if payload is not None else None
    headers = {"Content-Type": "application/json"}
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(
        BASE + path,
        data=data,
        method=method,
        headers=headers,
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            body = json.loads(resp.read().decode() or "{}")
            actual = resp.status
    except urllib.error.HTTPError as e:
        body = json.loads(e.read().decode() or "{}")
        actual = e.code
    if actual == expect:
        passed += 1
        print(f"[PASS] {method} {path} -> {actual}")
    else:
        failed += 1
        print(f"[FAIL] {method} {path} 期望 {expect}，实际 {actual}：{body}")
    return body


def login(username, password):
    """登录并把令牌写入模块级 TOKEN，后续业务请求自动带上。"""
    global TOKEN
    body = call("POST", "/auth/login", {"username": username, "password": password})
    TOKEN = body.get("access_token", "")
    if not TOKEN:
        print("登录失败，终止")
        sys.exit(1)


def main():
    health = call("GET", "/health")
    if health.get("status") != "ok":
        print("健康检查异常，终止")
        sys.exit(1)

    # 业务接口需要登录，用教师账号取令牌（教师具备全部业务增删改查权限）
    login("teacher", "Teacher@123456")

    # 清理上一次运行遗留的测试学生（保证脚本可重复执行）
    leftover = call("GET", "/students?q=20249999")
    for item in leftover.get("items", []):
        if item["student_id"] == "20249999":
            call("DELETE", f"/students/{item['id']}")

    student_payload = {
        "student_id": "20249999",
        "name": "测试同学",
        "gender": "male",
        "class_name": "计算机2401",
        "phone": "13900000000",
        "email": "test@example.com",
        "dormitory": "C-999",
        "enrollment_date": "2024-09-01",
        "status": "active",
    }
    student = call("POST", "/students", student_payload, expect=201)
    sid = student["id"]

    # 学号唯一约束 -> 409
    call("POST", "/students", student_payload, expect=409)
    # 邮箱格式错误 -> 422
    call("POST", "/students", {**student_payload, "student_id": "20249998", "email": "bad-email"}, expect=422)
    # 搜索
    call("GET", "/students?q=%E6%B5%8B%E8%AF%95")

    score_payload = {
        "student_id": sid,
        "course_name": "高等数学",
        "semester": "2024-2025-1",
        "score": 91.5,
        "exam_type": "exam",
    }
    score = call("POST", "/scores", score_payload, expect=201)
    call("POST", "/scores", score_payload, expect=409)
    call("POST", "/scores", {**score_payload, "score": 120}, expect=422)
    stats = call("GET", "/scores/stats?semester=2024-2025-1")
    if stats.get("count", 0) < 1:
        print("[FAIL] 成绩统计应为至少 1 条")
        globals()["failed"] += 1

    att_payload = {"student_id": sid, "date": "2026-10-26", "status": "present"}
    att = call("POST", "/attendances", att_payload, expect=201)
    call("POST", "/attendances", att_payload, expect=409)

    act_payload = {
        "title": "冒烟测试活动",
        "category": "meeting",
        "date": "2026-10-20",
        "location": "教三-101",
        "organizer": "测试同学",
        "status": "planned",
        "description": "smoke test",
    }
    act = call("POST", "/activities", act_payload, expect=201)

    call("GET", "/dashboard/stats")

    detail = call("GET", f"/students/{sid}")
    if not detail.get("scores"):
        print("[FAIL] 学生详情应包含成绩记录")
        globals()["failed"] += 1

    call("PUT", f"/students/{sid}", {**student_payload, "name": "测试同学甲"}, expect=200)
    call("PUT", f"/scores/{score['id']}", {**score_payload, "score": 88}, expect=200)
    call("PUT", f"/attendances/{att['id']}", {**att_payload, "status": "late"}, expect=200)
    call("PUT", f"/activities/{act['id']}", {**act_payload, "status": "done"}, expect=200)

    # 删除学生：成绩与考勤应级联删除
    result = call("DELETE", f"/students/{sid}")
    if result.get("scores_deleted") != 1 or result.get("attendances_deleted") != 1:
        print(f"[FAIL] 级联删除数量异常：{result}")
        globals()["failed"] += 1
    call("GET", f"/students/{sid}", expect=404)
    # 活动模块按文档约定不提供单条查询，用列表检索验证
    listed = call("GET", "/activities?q=%E5%86%92%E7%83%9F%E6%B5%8B%E8%AF%95")
    if not any(a["id"] == act["id"] for a in listed.get("items", [])):
        print("[FAIL] 活动列表应包含刚创建的活动")
        globals()["failed"] += 1
    call("DELETE", f"/activities/{act['id']}")

    print(f"\n通过 {passed} 项，失败 {failed} 项")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
