# 班级事务管理系统 · AI 构建提示词（前后端分离版）

本文件提供一套可直接复制给 AI 编程助手的提示词，按"主提示词 + 四个阶段提示词 + 验收提示词"组织。配套文档为同目录的《班级事务管理系统-说明文档.md》（v2.1），数据库字段、接口清单、部署配置均以该文档为准。

## 使用说明

1. 把本文件与说明文档一起放到项目的 `docs/` 目录，AI 可读取文件时，提示词中已要求它先阅读这两份文档；
2. 先粘贴"主提示词"建立工程骨架与全局约束，等待 AI 复述验收标准后再放手执行；
3. 每完成一个阶段，粘贴对应阶段的验收提示词让其自测，你确认通过后，再粘贴下一阶段提示词；
4. 如果 AI 上下文有限，可把阶段提示词再拆成两三次小任务下发，约束不变。

---

## 一、主提示词（建立工程时粘贴）

```text
你是一名资深全栈工程师，熟悉 Vue 3 与 FastAPI。请帮我构建"班级事务管理系统"（前后端分离），严格遵守以下约定。

【硬性技术栈】
- 前端：Vue 3（<script setup> + Composition API）+ Vite + Vue Router 4 + Pinia + Axios + ECharts 5（npm 安装，组件封装使用）
- 后端：Python 3.13 + FastAPI + SQLAlchemy 2.x + Pydantic v2 + Uvicorn
- 认证：PyJWT（HS256）签发令牌；密码用标准库 PBKDF2-HMAC-SHA256 加盐哈希，不引 passlib/bcrypt
- 数据库：SQLite（backend/classms.db）
- 部署：Nginx（托管前端构建产物 + 反向代理 /api）+ Uvicorn
- 全中文界面，UTF-8 编码

【项目结构】
- backend/：FastAPI 应用（app/main.py、database.py、security.py、deps.py、models.py、schemas.py、enums.py、seed.py、routers/，其中 routers 含 auth.py 与 users.py）
- frontend/：Vue 3 应用（src 下 api/、stores/（含 auth.js）、components/、views/、router/（含 guard.js）、composables/、utils/（含 permissions.js）、styles/）
- deploy/：nginx.conf、classms.service、README.md
- 需求细节（数据库字段、接口清单、统计口径）以 docs/班级事务管理系统-说明文档.md 为准，先阅读该文档再动手

【开发顺序】严格分阶段推进。每阶段结束必须实际运行验证（前端 npm run dev 逐页检查；后端 uvicorn 启动后通过 /docs 与 curl 自测），向我汇报验收结果，等我确认后再进入下一阶段：
1. 阶段一 Vue 前端可交互页面：不建后端；五个页面（看板/学生/成绩/考勤/活动）用 mock 数据；路由、布局、BaseChart 封装、搜索筛选分页、新增编辑弹窗、删除确认全部可用；看板 5 张 ECharts 图表渲染成功；
2. 阶段二 FastAPI 后端 + 联调：按说明文档第 5、6 节建 models/schemas/routers，实现全部 REST 端点；前端 api/ 层切换为 axios 真实请求；走通增删改查全流程；
3. 阶段三 字段完善 + 种子 + 真实看板：补齐全部字段与约束；编写 app/seed.py（python -m app.seed，30 名学生等演示数据，可重复执行）；看板对接 /api/dashboard/stats 真实聚合。
4. 阶段四 登录注册 + 四级角色权限：按说明文档第 3 节实现 root/teacher/monitor/student 四级角色；JWT 登录态；前端路由守卫与按钮级权限；用户管理页仅 root 可见；后端对每个端点独立校验角色。

【代码质量】前端组件化、视图只负责编排；请求统一走 api/ 层；后端全量类型注解、分层清晰；关键处中文注释；不引入需求之外的功能。

【现在开始】先阅读 docs/ 下两份文档，用 5 行以内复述你对三个阶段验收标准的理解，然后执行阶段一第 1 步：创建 frontend/ 目录并初始化 Vite + Vue 3 工程。
```

---

## 二、阶段一提示词：Vue 3 可交互前端

```text
进入阶段一：Vue 3 可交互前端。本阶段不创建任何后端代码，数据全部用 mock。请完成：

1. frontend/ 目录初始化 Vite 工程（npm create vite@latest frontend -- --template vue），安装 vue-router、pinia、axios、echarts；
2. vite.config.js：配置 @ 别名指向 src/；server.proxy 将 /api 代理到 http://127.0.0.1:8000（阶段二启用，先配好）；
3. main.js 创建应用并挂载 pinia 与 router；App.vue 只放 <router-view> 与全局 Toast 组件；
4. components/MainLayout.vue：左侧深色侧边栏（系统名 + 5 个导航项：数据看板/学生管理/成绩管理/考勤管理/班级活动）+ 顶栏（当前页标题 + "管理员"占位）+ 内容区 + 页脚；用 useRoute() 判断当前导航项高亮；
5. router/index.js：/、/students、/scores、/attendances、/activities 五个路由，createWebHistory；
6. mock/data.js + stores/mock.js：不少于 8 名学生、成绩、考勤、活动数据；mock store 提供列表查询（分页/搜索/筛选）与增删改方法；
7. api/ 层（students.js、scores.js、attendances.js、activities.js、dashboard.js）：本阶段用 Promise 包装 mock store，文件头标注"阶段二替换为真实接口"；视图层只调用这些函数；
8. components/BaseChart.vue：props 接收 option；mounted 时 echarts.init；watch(option, { deep: true }) 时 setOption；ResizeObserver 监听容器尺寸变化并调用 chart.resize；onBeforeUnmount 时 dispose；
9. components/StatCard.vue；components/ConfirmDialog.vue（props 控制显隐，含标题、正文、确认/取消事件）；components/AppToast.vue 配合 stores/ui.js 实现 success/error 消息，3 秒自动消失；
10. views/DashboardView.vue：5 张统计卡片 + 5 个图表（成绩分布柱状图、学期平均分折线图、考勤状态环形图、性别比例饼图、近 6 个月活动柱状图），数据由 mock 聚合计算；
11. views/StudentView.vue、ScoreView.vue、AttendanceView.vue、ActivityView.vue：工具栏（搜索框、筛选下拉、新增按钮）、表格（列与说明文档 4.2 至 4.5 一致）、分页器、新增/编辑弹窗表单（校验：必填、学号唯一、分数 0 到 100、邮箱格式）、删除确认弹窗；
12. styles/style.css：主色 #4F46E5、深色侧边栏、浅灰内容区、卡片圆角 8px 以内、表格斑马纹、按钮分主次；桌面优先，768px 以上窄屏不破版。

完成后请：运行 npm run dev，逐页访问五个路由，确认图表渲染、交互可用、控制台无报错；汇报结果并停下来等我确认，不要提前写后端。
```

---

## 三、阶段二提示词：FastAPI 后端 + 前后端联调

```text
进入阶段二：FastAPI 后端 + 前后端联调。字段与接口以 docs/班级事务管理系统-说明文档.md 第 5、6 节为准：

1. backend/ 目录；python -m venv .venv 并激活；pip install fastapi 'uvicorn[standard]' sqlalchemy pydantic pydantic-settings；生成 requirements.txt 并锁定实际安装版本；
2. app/database.py：create_engine("sqlite:///./classms.db", connect_args={"check_same_thread": False})、SessionLocal、Base（DeclarativeBase）、get_db 依赖；
3. app/enums.py：Gender、StudentStatus、ExamType、AttendanceStatus、ActivityCategory、ActivityStatus（str, Enum）；
4. app/models.py：Student/Score/Attendance/Activity 四张表，含外键、唯一约束、索引、relationship(cascade="all, delete-orphan")；
5. app/schemas.py：每个资源 Create/Update/Out 三件套（Pydantic v2，model_config = ConfigDict(from_attributes=True)）；分数 Field(ge=0, le=100)；
6. app/routers/：students.py、scores.py、attendances.py、activities.py、dashboard.py，实现第 6 节全部端点；列表统一返回 {items, total, page, page_size}；DELETE /api/students/{id} 统计并返回级联删除条数；捕获 IntegrityError 转 HTTPException(409, 中文说明)；
7. app/main.py：FastAPI(title="班级事务管理系统", version="2.0.0")；CORS 放行 http://localhost:5173 与 http://127.0.0.1:5173；include_router 并统一 prefix=/api；GET /api/health；
8. uvicorn app.main:app --reload 启动；通过 /docs 逐个自测端点，列出每个端点的请求与响应摘要；
9. 前端联调：api/ 层改为 axios 真实请求（request.js 统一 baseURL="/api"、响应拦截器解包数据、错误拦截器提取 detail 并 toast）；移除 mock store 依赖；列表页增加 loading 状态；409/422 错误展示中文提示；
10. 学生详情：GET /api/students/{id}，在弹窗或抽屉中展示成绩与考勤摘要。

完成后请：走通"新增 2 名学生、录入成绩、记录考勤、创建活动、编辑、删除"全流程；验证删除学生时前端提示级联条数；验证重复学号、重复成绩返回 409 且前端有中文提示；汇报后停下来等我确认。
```

---

## 四、阶段三提示词：数据库字段与数据完善

```text
进入阶段三：数据库字段与数据完善。任务如下：

1. 对照说明文档第 5 节核对 models.py：补齐 email、dormitory、status、remark、description、created_at、updated_at 等全部字段与默认值；核对唯一约束、索引、排序；
2. 删库重建：删除 backend/classms.db（如有），由 seed 重建；本项目不引入 Alembic；
3. app/seed.py：python -m app.seed 可重复执行；生成 30 名学生（学号 20240101 至 20240130，常见中文名，性别大致均衡）、每人 5 门课程（高等数学、线性代数、大学英语、数据结构、计算机组成原理）连续 2 个学期的成绩（60 至 95 之间，保留 1 位小数）、近 30 天工作日考勤（约九成 present，其余随机 late/leave/absent）、10 条班级活动（日期覆盖近 6 个月，类型与状态分布均匀）；使用固定随机种子保证可复现；结束时打印各类数据条数；
4. routers/dashboard.py 真实聚合：cards（总数/在读/男女/平均分/本周出勤率/活动数）、score_distribution、semester_avg、attendance_ratio、gender_ratio、activity_monthly，返回结构严格匹配说明文档第 6 节示例；
5. 前端 DashboardView 改为调用 /api/dashboard/stats；无数据场景显示"暂无数据"；
6. 验证四个模块的筛选组合（如成绩按学期加课程、考勤按日期区间加状态）结果正确。

完成后请：运行 seed 后用 sqlite3 查询核对看板各数字；逐页确认图表与数据库一致；汇报后停下来等我确认。
```

---

## 五、阶段四提示词：登录注册与四级角色权限

```text
进入阶段四：登录注册 + 四级角色权限。按说明文档第 3、3.1、4.6、4.7、5.6 节执行：

1. 后端 users 表与认证：
   - models.py 增加 User（username 唯一索引、password_hash、role、real_name、status、时间戳）；
   - enums.py 增加 Role（root/teacher/monitor/student）；
   - app/security.py：密码用标准库 hashlib.pbkdf2_hmac 加盐哈希（格式 pbkdf2_sha256$迭代次数$盐$哈希值），校验用 hmac.compare_digest 常量时间比较；JWT 用 PyJWT 签发，载荷含 sub 与 role，密钥从环境变量 SECRET_KEY 读取，过期时间可用 ACCESS_TOKEN_EXPIRE_MINUTES 调整；
   - app/deps.py：get_current_user 解析 Authorization: Bearer 令牌（缺失或无效返回中文 401，账号禁用返回 403）；require_roles(*roles) 生成角色校验依赖；
2. routers/auth.py：POST /auth/login（用户名或密码错误统一提示"用户名或密码错误"，不暴露账号是否存在）、POST /auth/register（固定 student 角色，重名 409）、GET /auth/me；
3. routers/users.py：用户增删改查，整个 router 仅 root 可访问；禁止删除自己与最后一个 root；
4. 四个业务 router 加权限：读操作要求登录；POST/PUT 要求 root/teacher/monitor；DELETE 要求 root/teacher；越权返回 403；
5. seed.py 增加四个演示账号 root/teacher/monitor/student，密码统一为「登录名首字母大写 + @123456」，结束时一并打印；
6. 前端：stores/auth.js（token 存 localStorage）、api/request.js 拦截器带 Bearer 令牌并在 401 时清理登录态、router/guard.js 路由守卫（未登录跳 /login 并记录 redirect，登录后回跳；已登录访问登录页回首页；meta.roles 校验角色）、utils/permissions.js 权限矩阵、composables/usePermission.js；
7. 页面：LoginView、RegisterView、UserView（仅 root）；MainLayout 顶栏显示姓名/角色/退出，侧边栏按权限显示用户管理入口；四个业务页按角色隐藏新增/编辑/删除按钮。

完成后请：写 scripts/auth_test.py 覆盖权限矩阵（四个角色 × 读/写/删/用户管理），全部通过；用真实浏览器逐角色登录，截图确认按钮显隐；冒烟测试需先登录取令牌；汇报后停下来等我确认。
```

---

## 六、部署提示词：Nginx + Uvicorn

```text
进入部署阶段：Nginx + Uvicorn。任务如下：

1. backend/requirements.txt 锁定版本；确认 uvicorn 生产启动命令（--host 127.0.0.1:8000 --workers 3，不加 --reload）；
2. app/main.py 支持从环境变量 CORS_ORIGINS（逗号分隔）读取允许来源，生产默认不放行 *；
3. 前端执行 npm run build 生成 frontend/dist/；
4. deploy/nginx.conf：listen 80；root 指向 frontend/dist；location /api/ proxy_pass 到 127.0.0.1:8000 并传递 Host、X-Real-IP、X-Forwarded-For、X-Forwarded-Proto；location / 使用 try_files $uri $uri/ /index.html 支持 history 路由；
5. deploy/classms.service（Uvicorn 的 systemd 单元）与 deploy/README.md：给出上传代码、建 venv、pip install、seed、npm ci、build、启动服务、nginx -t 并 reload 的完整命令清单；
6. 本地验证：uvicorn 多 worker 启动并用 curl 检查 /api/health；确认 vite build 成功、dist 产物完整。

完成后请汇报：构建产物清单、启动命令、nginx 关键配置、验收步骤。
```

---

## 七、阶段验收提示词（每阶段通用）

```text
请对当前阶段做完整自测并汇报：
1. 前端：npm run dev（或 build）无错误；列出五个路由的访问结果；浏览器控制台无报错；5 张图表容器有实际渲染而非空白；
2. 后端（阶段二起）：uvicorn 启动无报错；用 curl 逐个请求端点，列出状态码与响应摘要；/docs 可打开；
3. 对照 docs/班级事务管理系统-说明文档.md 第 11 节验收清单逐项检查，通过项打勾，未通过项说明原因；
4. 列出本阶段新增与改动的全部文件。
未通过项先给出修复计划再动手，不要进入下一阶段。
```

---

## 八、防跑偏约束（如 AI 偏离，粘贴本节）

```text
纠正以下行为，立即回到约定：
1. 禁止引入 Element Plus、Ant Design Vue 等 UI 组件库，样式全部手写 CSS；
2. 前端依赖只允许 vue、vue-router、pinia、axios、echarts 及其构建工具，不得再加 Tailwind 或其他状态库；
3. 禁止更换数据库（保持 SQLite），禁止引入 Redis、Celery、消息队列；
4. 后端禁止在路由里手写 SQL，全部走 SQLAlchemy ORM；
5. ECharts 必须通过 BaseChart.vue 组件封装使用，不允许在视图里散落 echarts.init；
6. 所有用户可见文案使用中文，接口错误必须有中文提示；
7. 每阶段必须真实运行验证，不接受"应该可以"式结论；
8. 未经我确认，不得提前进入下一阶段，不得顺手做需求之外的重构。
```

## 九、提示词与说明文档的对应关系

| 提示词 | 对应说明文档章节 |
| --- | --- |
| 主提示词 | 第 1、2、7 节（概述、技术栈、三阶段计划） |
| 阶段一 | 第 4 节功能需求、第 7 节阶段一、第 10 节目录结构 |
| 阶段二 | 第 5 节数据库设计、第 6 节接口设计、第 7 节阶段二 |
| 阶段三 | 第 5.5 节统计口径、第 7 节阶段三 |
| 阶段四 | 第 3、3.1 节角色与认证、第 4.6、4.7 节登录注册与用户管理、第 5.6 节用户表、第 6 节鉴权约定 |
| 部署 | 第 9 节部署方案 |
| 验收 | 第 11 节验收清单 |
