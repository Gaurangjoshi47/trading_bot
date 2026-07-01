"""Centralised logging configuration.

Every request, response and error in the application is logged to a
rotating log file (logs/bot.log) as well as the console, so behaviour is
fully auditable without cluttering the terminal UI.
"""

from __future__ import annotations

import logging
import os
from logging.handlers import RotatingFileHandler

_LOGGER_NAME = "trading_bot"


def setup_logging(log_dir: str = "logs", log_file: str = "bot.log") -> logging.Logger:
    """Configure and return the application-wide logger.

    Uses a `RotatingFileHandler` so bot.log never grows unbounded:
    it rotates at 1 MB, keeping 5 backups.
    """
    os.makedirs(log_dir, exist_ok=True)
    log_path = os.path.join(log_dir, log_file)

    logger = logging.getLogger(_LOGGER_NAME)

    # Avoid attaching duplicate handlers if this is called more than once
    # (e.g. once from CLI, once from Streamlit within the same process).
    if logger.handlers:
        return logger

    logger.setLevel(logging.DEBUG)

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    file_handler = RotatingFileHandler(
        log_path, maxBytes=1_000_000, backupCount=5, encoding="utf-8"
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)

    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.WARNING)
    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    return logger


def get_logger() -> logging.Logger:
    """Return the shared application logger (call `setup_logging` first)."""
    return logging.getLogger(_LOGGER_NAME)
