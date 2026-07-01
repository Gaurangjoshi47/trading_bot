"""Environment / configuration loading.

Single responsibility: read configuration from the environment (via a
.env file in development) and expose it as a typed, validated object.
Nothing else in the codebase should call `os.environ` directly.
"""

from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

from bot.exceptions import ConfigurationError

# Load variables from a .env file into the process environment.
# `override=False` means real environment variables always win, which is
# friendlier for CI / containers where secrets are injected directly.
load_dotenv(override=False)


@dataclass(frozen=True)
class Settings:
    """Immutable application settings."""

    api_key: str
    api_secret: str
    testnet: bool = True
    log_dir: str = "logs"
    log_file: str = "bot.log"
    order_history_file: str = "order_history.json"
    request_timeout: int = 10
    max_retries: int = 3
    retry_backoff_seconds: float = 1.5


def load_settings() -> Settings:
    """Load and validate settings from the environment.

    Raises:
        ConfigurationError: if required variables are missing or empty.
    """
    api_key = os.getenv("BINANCE_API_KEY", "").strip()
    api_secret = os.getenv("BINANCE_API_SECRET", "").strip()

    if not api_key or not api_secret:
        raise ConfigurationError(
            "BINANCE_API_KEY and BINANCE_API_SECRET must be set. "
            "Copy .env.example to .env and fill in your Binance "
            "Futures Testnet credentials."
        )

    testnet = os.getenv("BINANCE_TESTNET", "true").strip().lower() != "false"

    return Settings(
        api_key=api_key,
        api_secret=api_secret,
        testnet=testnet,
        log_dir=os.getenv("LOG_DIR", "logs"),
        log_file=os.getenv("LOG_FILE", "bot.log"),
        order_history_file=os.getenv("ORDER_HISTORY_FILE", "order_history.json"),
        request_timeout=int(os.getenv("REQUEST_TIMEOUT", "10")),
        max_retries=int(os.getenv("MAX_RETRIES", "3")),
        retry_backoff_seconds=float(os.getenv("RETRY_BACKOFF_SECONDS", "1.5")),
    )
