"""Custom exception hierarchy for the trading bot.

Keeping our own exception types means the CLI / UI layers never need to
know about the internals of the Binance SDK - they only need to catch
`TradingBotError` (or one of its subclasses) and show a friendly message.
"""

from __future__ import annotations


class TradingBotError(Exception):
    """Base class for all trading-bot specific errors."""


class ConfigurationError(TradingBotError):
    """Raised when required configuration (e.g. API keys) is missing or invalid."""


class ValidationError(TradingBotError):
    """Raised when user-supplied order input fails validation."""


class OrderExecutionError(TradingBotError):
    """Raised when Binance rejects an order or the request otherwise fails."""


class NetworkError(TradingBotError):
    """Raised when a network-level failure (timeout, connection error) occurs."""
