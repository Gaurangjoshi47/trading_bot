"""Binance client factory.

Single responsibility: build and return an authenticated Binance Futures
Testnet client. No order logic, no validation, no CLI code lives here.
"""

from __future__ import annotations

import requests
from binance.client import Client
from binance.exceptions import BinanceAPIException

from bot.config import Settings
from bot.exceptions import ConfigurationError, NetworkError
from bot.logging_config import get_logger

logger = get_logger()

FUTURES_TESTNET_URL = "https://testnet.binancefuture.com"


def create_client(settings: Settings) -> Client:
    """Create an authenticated python-binance `Client` pointed at the
    Futures Testnet.

    Args:
        settings: Loaded application settings containing API credentials.

    Returns:
        A ready-to-use `binance.client.Client` instance.

    Raises:
        ConfigurationError: if the client cannot be constructed.
    """
    try:
        client = Client(
            api_key=settings.api_key,
            api_secret=settings.api_secret,
            testnet=settings.testnet,
        )
        # Point the futures REST endpoint at the testnet base URL explicitly,
        # since python-binance's `testnet` flag primarily affects the
        # spot API base URL in some versions.
        if settings.testnet:
            client.FUTURES_URL = FUTURES_TESTNET_URL + "/fapi"
        logger.debug("Binance client created (testnet=%s)", settings.testnet)
        return client
    except BinanceAPIException as exc:
        logger.error("Binance rejected client credentials: %s", exc)
        raise ConfigurationError(
            f"Binance rejected your API key/secret. Double-check them in .env: {exc}"
        ) from exc
    except (requests.exceptions.ConnectionError, requests.exceptions.Timeout) as exc:
        logger.error("Network error while creating Binance client: %s", exc)
        raise NetworkError(f"Could not reach Binance Futures Testnet: {exc}") from exc
    except Exception as exc:  # noqa: BLE001 - final safety net
        logger.error("Failed to create Binance client: %s", exc)
        raise ConfigurationError(f"Could not create Binance client: {exc}") from exc
