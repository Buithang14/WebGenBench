"""Centralized Loguru logging configuration."""

import sys
from contextlib import contextmanager
from typing import Optional

from loguru import logger

from common.config.paths import LOGS_DIR

LOGS_DIR.mkdir(parents=True, exist_ok=True)
LOG_FILE = LOGS_DIR / "webgenbench.log"

logger.remove()

logger.add(
    sys.stdout,
    colorize=True,
    format=(
        "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | "
        "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>"
    ),
    level="INFO",
)

logger.add(
    str(LOG_FILE),
    rotation="10 MB",
    retention="14 days",
    encoding="utf-8",
    format="{time:YYYY-MM-DD HH:mm:ss.SSS} | {level: <8} | {name}:{function}:{line} - {message}",
    level="DEBUG",
)


@contextmanager
def run_log_context(run_id: str, ide_name: Optional[str] = None):
    """Context helper gắn thông tin run_id/ide vào Loguru contextualize."""
    with logger.contextualize(run_id=run_id, ide_name=ide_name or "unknown"):
        yield


__all__ = ["logger", "LOG_FILE", "run_log_context"]
