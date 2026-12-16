"""Application logging: console + rotating file logs for the backend."""

from __future__ import annotations

import logging
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path

from app.core.config import BACKEND_DIR, settings

_CONFIGURED = False


def setup_logging() -> None:
    """Configure one root logger for the whole API (safe to call twice)."""
    global _CONFIGURED
    if _CONFIGURED:
        return

    log_dir = Path(settings.LOG_DIR)
    if not log_dir.is_absolute():
        log_dir = BACKEND_DIR / log_dir
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / "driveease.log"

    level = getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO)
    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    console = logging.StreamHandler(sys.stdout)
    console.setFormatter(formatter)

    file_handler = RotatingFileHandler(
        log_file, maxBytes=2_000_000, backupCount=5, encoding="utf-8"
    )
    file_handler.setFormatter(formatter)

    root = logging.getLogger()
    root.setLevel(level)
    root.handlers.clear()
    root.addHandler(console)
    root.addHandler(file_handler)

    # Keep noisy third-party loggers quiet so our own lines stay readable.
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("aiomysql").setLevel(logging.WARNING)

    _CONFIGURED = True
    logging.getLogger("driveease").info(
        "Logging ready. File: %s (level %s)", log_file, settings.LOG_LEVEL.upper()
    )


def get_logger(name: str = "driveease") -> logging.Logger:
    """Return a logger that writes to the shared log file."""
    setup_logging()
    return logging.getLogger(name if name.startswith("driveease") else f"driveease.{name}")
