"""
日志工具测试
"""
import logging

from app.utils.logger import get_logger


def test_get_logger_returns_logger():
    logger = get_logger("test.logger")
    assert isinstance(logger, logging.Logger)


def test_get_logger_same_name_same_instance():
    a = get_logger("test.same")
    b = get_logger("test.same")
    assert a is b


def test_get_logger_has_handlers():
    logger = get_logger("test.handlers")
    assert len(logger.handlers) > 0
