# 部署说明（Nginx + Uvicorn）

本目录是生产部署所需的配置样例，目标路径约定为 `/var/www/classms`，与说明文档第 9 节一致。

## 1. 制品准备

```bash
# 后端依赖（含 gunicorn，可选进程管理器）
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 前端构建产物
cd ../frontend
npm ci
npm run build     # 生成 frontend/dist/
```

## 2. 数据库初始化

```bash
cd backend
python -m app.seed
```

种子脚本采用删库重建策略，可重复执行；灌入 30 名学生、300 条成绩、近 30 天考勤与 10 条班级活动，
结束时打印各类数据条数。若服务器上已有 `classms.db`，执行前请确认可被覆盖。

## 3. 启动服务

把本目录两个文件放到服务器对应位置：

```bash
sudo cp classms.service /etc/systemd/system/classms.service
sudo cp nginx.conf /etc/nginx/sites-available/classms
sudo ln -s /etc/nginx/sites-available/classms /etc/nginx/sites-enabled/classms
```

修改 `classms.service` 里的 `CORS_ORIGINS` 为实际域名，`nginx.conf` 里的 `server_name` 同理。

`SECRET_KEY` 是 JWT 签名密钥，务必改成一串足够长的随机字符，否则任何人都能自签令牌登录；
`ACCESS_TOKEN_EXPIRE_MINUTES` 控制令牌有效期，默认 720 分钟。生成随机密钥可用：

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now classms
sudo nginx -t && sudo systemctl reload nginx
```

如需改用 Gunicorn 作为进程管理器，把 `ExecStart` 换成：

```bash
ExecStart=/var/www/classms/backend/.venv/bin/gunicorn -k uvicorn.workers.UvicornWorker -w 3 -b 127.0.0.1:8000 app.main:app
```

worker 数量参考 `2 × CPU 核心数 + 1`，课堂演示 3 个足够。

## 4. 验收

- 80 端口可访问首页与 `/students`、`/scores`、`/attendances`、`/activities` 五个路由，刷新深链不 404
- `curl http://127.0.0.1:8000/api/health` 返回 `{"status":"ok"}`
- 静态资源返回 200，看板五张图表正常渲染
- 四个模块的筛选组合、新增、编辑、删除均正常
- 图表数字与 `python -m app.seed` 打印的条数一致
- 未登录访问首页被重定向到 `/login`，用 `root` / `Root@123456` 登录后可进入用户管理页
- 用 student 角色登录时看不到新增、编辑、删除按钮

## 5. 常用运维命令

```bash
sudo systemctl status classms      # 查看服务状态
sudo journalctl -u classms -f      # 跟踪日志
sudo systemctl restart classms     # 重启后端
```

生产环境如需关闭接口文档，把 `backend/app/main.py` 中 `FastAPI(...)` 改为 `FastAPI(..., docs_url=None)`。
