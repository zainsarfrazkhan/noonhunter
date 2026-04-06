"""Structured logging setup using loguru."""
from __future__ import annotations

import sys
from loguru import logger

# Remove default handler
logger.remove()

# Console handler – human-readable in dev, JSON-like in prod
logger.add(
    sys.stderr,
    format=(
        "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
        "<level>{level: <8}</level> | "
        "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - "
        "<level>{message}</level>"
    ),
    level="INFO",
    colorize=True,
)

# File handler – rotation every 10 MB, keep 7 days
logger.add(
    "logs/noonhunter_{time:YYYY-MM-DD}.log",
    rotation="10 MB",
    retention="7 days",
    compression="zip",
    level="DEBUG",
    enqueue=True,
)


def get_logger(name: str):
    """Return a named logger bound to the given module name."""
    return logger.bind(name=name)


__all__ = ["logger", "get_logger"]
