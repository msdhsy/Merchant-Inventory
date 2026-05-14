"""日志配置"""
import logging
import sys


def setup_logging(debug: bool = True, level: str = "DEBUG"):
    """
    配置全局日志格式和级别
    
    格式: 时间 | 级别 | 模块名 | 消息
    """
    log_level = getattr(logging, level.upper(), logging.DEBUG) if debug else logging.INFO
    
    log_format = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
    date_format = "%Y-%m-%d %H:%M:%S"
    
    logging.basicConfig(
        level=log_level,
        format=log_format,
        datefmt=date_format,
        stream=sys.stderr,
    )
    
    return logging.getLogger("app")
