"""记账 App — FastAPI 主程序"""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import settings
from database import init_db
from router_user import router as user_router
from router_transactions import router as tx_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """启动时自动建表"""
    await init_db()
    yield


app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    lifespan=lifespan,
)

# CORS — 开发阶段允许所有来源
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(user_router, prefix="/api")
app.include_router(tx_router, prefix="/api")


@app.get("/api/health")
async def health():
    return {"status": "ok"}
