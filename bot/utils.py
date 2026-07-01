"""Small shared helpers: retry decorator and JSON order-history storage."""

from __future__ import annotations

import functools
import json
import os
import time
from datetime import datetime, timezone
from typing import Any, Callable, TypeVar

from bot.exceptions import NetworkError
from bot.logging_config import get_logger

logger = get_logger()

T = TypeVar("T")


def utc_now_iso() -> str:
    """Return the current UTC time as an ISO-8601 string."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def retry(
    max_retries: int = 3,
    backoff_seconds: float = 1.5,
    retry_on: tuple[type[Exception], ...] = (NetworkError, ConnectionError, TimeoutError),
) -> Callable[[Callable[..., T]], Callable[..., T]]:
    """Retry a function with exponential backoff on transient network errors.

    Only retries on the exception types listed in `retry_on` - genuine
    validation or API rejection errors are never retried.
    """

    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @functools.wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> T:
            attempt = 0
            delay = backoff_seconds
            while True:
                try:
                    return func(*args, **kwargs)
                except retry_on as exc:
                    attempt += 1
                    if attempt > max_retries:
                        logger.error(
                            "Max retries (%s) exceeded for %s: %s",
                            max_retries,
                            func.__name__,
                            exc,
                        )
                        raise
                    logger.warning(
                        "Transient error in %s (attempt %s/%s): %s. Retrying in %.1fs...",
                        func.__name__,
                        attempt,
                        max_retries,
                        exc,
                        delay,
                    )
                    time.sleep(delay)
                    delay *= 2

        return wrapper

    return decorator


def append_order_history(filepath: str, order_record: dict) -> None:
    """Append a single order record to a local JSON history file.

    The file is a JSON array; if it doesn't exist yet (or is corrupted)
    it is created/reset gracefully instead of crashing the app.
    """
    history: list[dict] = []

    if os.path.exists(filepath):
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                content = f.read().strip()
                history = json.loads(content) if content else []
                if not isinstance(history, list):
                    history = []
        except (json.JSONDecodeError, OSError) as exc:
            logger.warning("Could not read existing order history (%s), starting fresh.", exc)
            history = []

    history.append(order_record)

    try:
        os.makedirs(os.path.dirname(filepath) or ".", exist_ok=True)
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(history, f, indent=2, default=str)
    except OSError as exc:
        logger.error("Failed to write order history to %s: %s", filepath, exc)


def load_order_history(filepath: str) -> list[dict]:
    """Load the local order history, returning an empty list if unavailable."""
    if not os.path.exists(filepath):
        return []
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            content = f.read().strip()
            return json.loads(content) if content else []
    except (json.JSONDecodeError, OSError) as exc:
        logger.warning("Could not read order history (%s).", exc)
        return []
