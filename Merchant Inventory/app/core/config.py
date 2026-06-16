from pathlib import Path
from pydantic_settings import BaseSettings


class Settings(BaseSettings):

    
    # 数据库
    DATABASE_URL: str = "postgresql+asyncpg://mac@/merchant_inventory?host=/tmp"
    
    # 项目
    PROJECT_NAME: str = "商家库存管理系统"
    DEBUG: bool = True
    
    # 日志
    LOG_LEVEL: str = "DEBUG"
    
    # JWT 鉴权
    JWT_SECRET: str = "change-me-in-production-please"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 60 * 24
    
    model_config = {
        "env_file": str(Path(__file__).resolve().parents[2] / ".env"),
        "env_file_encoding": "utf-8",
    }


settings = Settings()
