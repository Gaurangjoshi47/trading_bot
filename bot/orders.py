"""Order placement logic.

Contains the two public entry points required by the assignment:
`place_market_order` and `place_limit_order`. Both share a common
internal `_place_order` implementation to avoid duplicate code.
"""

from __future__ import annotations

from typing import Any

import requests
from binance.exceptions import BinanceAPIException, BinanceOrderException
from binance.client import Client

from bot.config import Settings
from bot.exceptions import NetworkError, OrderExecutionError
from bot.logging_config import get_logger
from bot.utils import append_order_history, retry, utc_now_iso

logger = get_logger()


def _place_order(
    client: Client,
    settings: Settings,
    symbol: str,
    side: str,
    order_type: str,
    quantity: float,
    price: float | None = None,
) -> dict[str, Any]:
    """Send an order to the Binance Futures Testnet and normalise the response.

    This is the single place that talks to the network; both
    `place_market_order` and `place_limit_order` delegate to it.
    """

    @retry(
        max_retries=settings.max_retries,
        backoff_seconds=settings.retry_backoff_seconds,
    )
    def _send() -> dict[str, Any]:
        params: dict[str, Any] = {
            "symbol": symbol,
            "side": side,
            "type": order_type,
            "quantity": quantity,
        }
        if order_type == "LIMIT":
            params["price"] = price
            params["timeInForce"] = "GTC"

        logger.info("Placing order request: %s", params)

        try:
            response = client.futures_create_order(**params)
        except (BinanceAPIException, BinanceOrderException) as exc:
            logger.error("Binance API rejected order: %s", exc)
            raise OrderExecutionError(f"Binance rejected the order: {exc.message if hasattr(exc, 'message') else exc}") from exc
        except (requests.exceptions.ConnectionError, requests.exceptions.Timeout) as exc:
            logger.error("Network error while placing order: %s", exc)
            raise NetworkError(f"Network error while contacting Binance: {exc}") from exc
        except requests.exceptions.RequestException as exc:
            logger.error("Request error while placing order: %s", exc)
            raise NetworkError(f"Request to Binance failed: {exc}") from exc

        logger.info("Order response: %s", response)
        return response

    raw_response = _send()

    order_record = {
        "order_id": raw_response.get("orderId"),
        "symbol": raw_response.get("symbol", symbol),
        "side": raw_response.get("side", side),
        "order_type": raw_response.get("type", order_type),
        "status": raw_response.get("status", "UNKNOWN"),
        "executed_qty": raw_response.get("executedQty", "0"),
        "avg_price": raw_response.get("avgPrice", raw_response.get("price", "0")),
        "requested_price": price,
        "timestamp": utc_now_iso(),
    }

    append_order_history(settings.order_history_file, order_record)

    return order_record


def place_market_order(
    client: Client,
    settings: Settings,
    symbol: str,
    side: str,
    quantity: float,
) -> dict[str, Any]:
    """Place a MARKET order on Binance Futures Testnet.

    Args:
        client: Authenticated Binance client.
        settings: Application settings (used for retry/history config).
        symbol: Trading pair, e.g. 'BTCUSDT'.
        side: 'BUY' or 'SELL'.
        quantity: Order quantity, must be > 0.

    Returns:
        A normalised dict describing the executed order.
    """
    return _place_order(
        client=client,
        settings=settings,
        symbol=symbol,
        side=side,
        order_type="MARKET",
        quantity=quantity,
        price=None,
    )


def place_limit_order(
    client: Client,
    settings: Settings,
    symbol: str,
    side: str,
    quantity: float,
    price: float,
) -> dict[str, Any]:
    """Place a LIMIT order on Binance Futures Testnet.

    Args:
        client: Authenticated Binance client.
        settings: Application settings (used for retry/history config).
        symbol: Trading pair, e.g. 'BTCUSDT'.
        side: 'BUY' or 'SELL'.
        quantity: Order quantity, must be > 0.
        price: Limit price, must be > 0.

    Returns:
        A normalised dict describing the executed order.
    """
    return _place_order(
        client=client,
        settings=settings,
        symbol=symbol,
        side=side,
        order_type="LIMIT",
        quantity=quantity,
        price=price,
    )
