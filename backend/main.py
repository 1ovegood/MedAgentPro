"""FastAPI 主入口."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.api.routes import router as api_router
from backend.api.sse import router as sse_router
from backend.config import get_settings
from backend.logger import logger
from backend.tools.registry import ToolRegistry


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期."""
    logger.info("🚀 MedAgentPro 启动中...")
    ToolRegistry.initialize()
    yield
    logger.info("🛑 MedAgentPro 关闭")


app = FastAPI(
    title="MedAgentPro",
    description="多智能体皮肤并发症问诊系统",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS
settings = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_list(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 路由
app.include_router(api_router, prefix="/api", tags=["api"])
app.include_router(sse_router, prefix="/api", tags=["sse"])


@app.get("/")
async def root():
    return {"message": "MedAgentPro API", "docs": "/docs"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host=settings.app_host, port=settings.app_port, reload=settings.app_env == "development")
