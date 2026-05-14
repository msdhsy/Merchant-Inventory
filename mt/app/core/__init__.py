"""数据库配置 + 引擎 + Session"""
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase

from app.core.config import settings

# 从配置加载，不再硬编码
DATABASE_URL = settings.DATABASE_URL

# 异步引擎
engine = create_async_engine(
    DATABASE_URL,
    echo=settings.DEBUG,       # 开发阶段打印 SQL 语句
    pool_size=5,
    max_overflow=10,
)

# Session 工厂
async_session = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)

# ORM 基类
class Base(DeclarativeBase):
    pass


async def init_db():
    """初始化数据库：创建所有表"""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def get_db():
    """依赖注入：获取数据库 session"""
    session = async_session()
    try:
        yield session
        await session.commit()
    except Exception:
        await session.rollback()
        raise
    finally:
        await session.close()
