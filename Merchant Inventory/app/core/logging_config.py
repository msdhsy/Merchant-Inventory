import logging
import sys


def setup_logging(debug: bool = True, level: str = "DEBUG"):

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
