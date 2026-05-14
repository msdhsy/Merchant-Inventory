"""FastAPI 应用入口"""
import logging
import time
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError

from app.core import init_db, engine
from app.core.config import settings
from app.core.logging_config import setup_logging
from app.api import router

# 初始化日志
logger = setup_logging(debug=settings.DEBUG, level=settings.LOG_LEVEL)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(" 应用启动中...")
    await init_db()
    logger.info(f" 数据库初始化完成 | {settings.DATABASE_URL}")
    logger.info(f" 项目: {settings.PROJECT_NAME} | 调试: {settings.DEBUG}")
    yield
    await engine.dispose()
    logger.info(" 数据库连接已关闭")


app = FastAPI(
    title=settings.PROJECT_NAME,
    description="AI agent 对接商家库存",
    version="0.2.0",
    lifespan=lifespan,
)


# ============================================================
# 全局异常处理
# ============================================================

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """兜底：所有未捕获异常 → 500 统一格式"""
    logger.exception(f"未捕获异常: {exc}")
    return JSONResponse(
        status_code=500,
        content={
            "code": 500,
            "message": "服务器内部错误",
            "data": "请稍后重试" if not settings.DEBUG else str(exc),
        },
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """请求参数校验失败 → 422"""
    logger.warning(f"请求校验失败: {exc.errors()}")
    return JSONResponse(
        status_code=422,
        content={
            "code": 422,
            "message": "请求参数错误",
            "data": exc.errors(),
        },
    )


# ============================================================
# 中间件：请求日志
# ============================================================

@app.middleware("http")
async def log_requests(request: Request, call_next):
    """记录每个请求的方法和耗时"""
    start = time.time()
    response = await call_next(request)
    duration = time.time() - start
    logger.info(f"{request.method} {request.url.path} → {response.status_code} ({duration:.3f}s)")
    return response


# ============================================================
# 路由
# ============================================================

@app.get("/", tags=["测试"])
def test():
    return {"message": f"{settings.PROJECT_NAME} 运行中"}


app.include_router(router)
