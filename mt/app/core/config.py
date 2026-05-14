"""配置管理 — 环境变量 + pydantic-settings"""
from pathlib import Path
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """全局配置，从 .env 文件或环境变量加载"""
    
    # 数据库
    DATABASE_URL: str = "postgresql+asyncpg://mac@/merchant_inventory?host=/tmp"
    
    # 项目
    PROJECT_NAME: str = "商家库存管理系统"
    DEBUG: bool = True
    
    # 日志
    LOG_LEVEL: str = "DEBUG"
    
    model_config = {
        "env_file": str(Path(__file__).resolve().parents[2] / ".env"),
        "env_file_encoding": "utf-8",
    }


settings = Settings()
