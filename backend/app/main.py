"""FastAPI 应用入口：CORS、路由注册、健康检查。"""

import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .database import Base, engine
from .routers import activities, attendances, auth, dashboard, scores, students, users

# 开发期自动建表；阶段三起由 seed 脚本负责数据
# 已有库缺表时（如新增 users 表）也会在这里补齐，无需手动迁移
Base.metadata.create_all(bind=engine)

app = FastAPI(title="班级事务管理系统", version="2.0.0", description="Vue 3 + FastAPI 前后端分离演示")

# CORS 来源从环境变量读取，默认放行 Vite 开发服务器
origins = [o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(students.router, prefix="/api")
app.include_router(scores.router, prefix="/api")
app.include_router(attendances.router, prefix="/api")
app.include_router(activities.router, prefix="/api")
app.include_router(dashboard.router, prefix="/api")
app.include_router(auth.router, prefix="/api")
app.include_router(users.router, prefix="/api")


@app.get("/api/health", tags=["健康检查"], summary="健康检查")
def health():
    return {"status": "ok"}
