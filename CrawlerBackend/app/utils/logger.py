"""日志工具：同时输出到控制台 + 文件"""
import logging
import os

from app.config import LOG_DIR

_FORMAT = "%(asctime)s - %(levelname)s - [%(name)s] - %(message)s" # name -- logger_name 


def get_logger(name: str = "crawler") -> logging.Logger:
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger

    logger.setLevel(logging.INFO)
    formatter = logging.Formatter(_FORMAT)

    # 控制台输出
    stream_handler = logging.StreamHandler()
    stream_handler.setLevel(logging.INFO)
    stream_handler.setFormatter(formatter)
    logger.addHandler(stream_handler)

    # 文件输出
    file_handler = logging.FileHandler(os.path.join(LOG_DIR, "crawler.log"), encoding="utf-8")
    file_handler.setLevel(logging.INFO)
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    return logger
