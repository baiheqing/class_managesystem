"""认证与权限矩阵测试：对运行中的服务逐项校验。

用法：先启动 uvicorn（app.main:app --port 8000）并执行过 python -m app.seed，
再运行 python scripts/auth_test.py
"""

import json
import urllib.error
import urllib.request

BASE = "http://127.0.0.1:8000/api"

DEMO = {
    "root": ("root", "Root@123456"),
    "teacher": ("teacher", "Teacher@123456"),
    "monitor": ("monitor", "Monitor@123456"),
    "student": ("student", "Student@123456"),
}

passed = 0
failed = 0


def request(method, path, payload=None, token=None, expect=200):
    """发起请求并按期望状态码记账，返回响应体。"""
    global passed, failed
    data = json.dumps(payload).encode() if payload is not None else None
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(BASE + path, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            body = json.loads(resp.read().decode() or "{}")
            actual = resp.status
    except urllib.error.HTTPError as e:
        body = json.loads(e.read().decode() or "{}")
        actual = e.code
    if actual == expect:
        passed += 1
        print(f"[PASS] {method} {path} ({_who(token)}) -> {actual}")
    else:
        failed += 1
        print(f"[FAIL] {method} {path} ({_who(token)}) 期望 {expect}，实际 {actual}：{body}")
    return body


_tokens = {}


def _who(token):
    for name, t in _tokens.items():
        if t == token:
            return name
    return "匿名"


def login_all():
    for role, (username, password) in DEMO.items():
        body = request("POST", "/auth/login", {"username": username, "password": password})
        _tokens[role] = body.get("access_token", "")
        assert body.get("user", {}).get("role") == role, f"{role} 登录后角色不符"


def main():
    login_all()

    # 登录失败与令牌校验
    request("POST", "/auth/login", {"username": "root", "password": "wrong"}, expect=401)
    request("POST", "/auth/login", {"username": "nosuch", "password": "x"}, expect=401)
    request("GET", "/students", expect=401)
    request("GET", "/students", token="not-a-real-token", expect=401)

    # 各角色读取业务数据
    for role in DEMO:
        request("GET", "/students?page=1&page_size=5", token=_tokens[role])
        request("GET", "/dashboard/stats", token=_tokens[role])

    # 用户管理仅 root 可访问
    request("GET", "/users", token=_tokens["root"])
    for role in ("teacher", "monitor", "student"):
        request("GET", "/users", token=_tokens[role], expect=403)

    # 写权限：root / teacher / monitor 可新增，student 不可
    new_student = {
        "student_id": "20990101",
        "name": "权限测试",
        "gender": "male",
        "class_name": "计算机2401",
        "phone": "13900000000",
        "email": "perm@example.com",
        "dormitory": "Z-999",
        "enrollment_date": "2024-09-01",
        "status": "active",
    }
    request("POST", "/students", new_student, token=_tokens["student"], expect=403)
    created = request("POST", "/students", new_student, token=_tokens["monitor"], expect=201)
    student_id = created.get("id")
    request("PUT", f"/students/{student_id}", dict(new_student, name="权限测试改"), token=_tokens["student"], expect=403)
    request("PUT", f"/students/{student_id}", dict(new_student, name="权限测试改"), token=_tokens["monitor"])

    # 删权限：root / teacher 可删，monitor / student 不可
    request("DELETE", f"/students/{student_id}", token=_tokens["monitor"], expect=403)
    request("DELETE", f"/students/{student_id}", token=_tokens["student"], expect=403)
    request("DELETE", f"/students/{student_id}", token=_tokens["teacher"])

    # 注册：默认 student 角色，重名 409
    reg = request(
        "POST",
        "/auth/register",
        {"username": "permuser", "password": "perm123456", "real_name": "注册测试"},
    )
    assert reg.get("user", {}).get("role") == "student", "自助注册角色应为 student"
    request(
        "POST",
        "/auth/register",
        {"username": "permuser", "password": "perm123456", "real_name": "注册测试"},
        expect=409,
    )

    # 清理注册出来的测试账号
    users = request("GET", "/users?q=permuser", token=_tokens["root"])
    for item in users.get("items", []):
        request("DELETE", f"/users/{item['id']}", token=_tokens["root"])

    # root 不能删除自己
    me = request("GET", "/auth/me", token=_tokens["root"])
    request("DELETE", f"/users/{me['id']}", token=_tokens["root"], expect=400)

    print(f"\n通过 {passed} 项，失败 {failed} 项")
    return 1 if failed else 0


if __name__ == "__main__":
    sys_exit = main()
    raise SystemExit(sys_exit)
