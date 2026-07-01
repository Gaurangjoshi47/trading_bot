# Binance Futures Testnet Trading Bot

A modular, production-ready Python application for placing **Market** and
**Limit** orders on the **Binance USDT-M Futures Testnet**, with both a
Rich-powered interactive CLI and an optional Streamlit web UI.

---

## Overview

This project is built as a clean, interview-quality reference implementation
of a trading bot. It focuses on:

- Clear separation of concerns (client / orders / validation / config / CLI)
- Safety: the app never crashes, secrets are never hardcoded, and every
  request/response is logged
- Reuse: the Streamlit UI calls the exact same backend functions as the CLI

> ⚠️ This project targets **Binance Futures Testnet only**
> (`https://testnet.binancefuture.com`). Do not point it at live Binance
> without a thorough security and risk review.

---

## Features

- Market and Limit orders, BUY and SELL, via an interactive CLI
- Input validation with friendly error messages (no silent failures)
- Rich-formatted order summary + confirmation prompt before placing an order
- Colored success/error output and a spinner while requests are in flight
- Rotating log file (`logs/bot.log`) capturing every request, response, and error
- Local order history persisted to `order_history.json`
- Automatic retry with exponential backoff on transient network failures
- Full exception hierarchy so the app degrades gracefully instead of crashing
- Optional Streamlit web UI reusing the same backend modules

---

## Project Structure

```
trading_bot/
├── main.py                 # Entry point (python main.py market|limit|menu|history)
├── streamlit_app.py        # Optional Streamlit web UI
├── .env.example             # Template for API credentials
├── requirements.txt
├── README.md
├── order_history.json      # Local order history (sample data included)
├── bot/
│   ├── __init__.py
│   ├── client.py            # Binance client factory (connection only)
│   ├── orders.py             # place_market_order / place_limit_order
│   ├── validators.py         # Standalone input validation functions
│   ├── config.py             # .env loading via python-dotenv
│   ├── logging_config.py     # Rotating file + console logging setup
│   ├── exceptions.py         # Custom exception hierarchy
│   ├── cli.py                 # Typer + Rich interactive CLI
│   └── utils.py               # Retry decorator, order-history persistence
└── logs/
    └── bot.log               # Sample log output
```

---

## Installation

Requires **Python 3.11+**.

```bash
git clone <your-repo-url>
cd trading_bot
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

---

## Setup / API Key Configuration

1. Create a Binance Futures Testnet account and generate API keys:
   https://testnet.binancefuture.com/

2. Copy the environment template and fill in your keys:

   ```bash
   cp .env.example .env
   ```

   ```env
   BINANCE_API_KEY=your_testnet_api_key_here
   BINANCE_API_SECRET=your_testnet_api_secret_here
   BINANCE_TESTNET=true
   ```

3. **Never commit your `.env` file.** It's already covered by `.gitignore`
   in a typical Python project — make sure to add one if you don't have it.

---

## Running Commands

### Place a market order
```bash
python main.py market
```

### Place a limit order
```bash
python main.py limit
```

### Interactive menu (Market / Limit / History / Exit)
```bash
python main.py menu
```

### View local order history
```bash
python main.py history
```

### Streamlit web UI
```bash
streamlit run streamlit_app.py
```

---

## Example Output

```
==============================
Binance Futures Trading Bot
==============================
  1. Market Order
  2. Limit Order
  3. View History
  4. Exit
==============================
Select an option: 1

Symbol (e.g. BTCUSDT): btcusdt
Side [BUY/SELL] (BUY): BUY
Quantity: 0.01

┌────────────── Order Summary ──────────────┐
│ Field       │ Value                        │
│ Symbol      │ BTCUSDT                      │
│ Side        │ BUY                          │
│ Order Type  │ MARKET                       │
│ Quantity    │ 0.01                         │
│ Price       │ Market Price                 │
└─────────────────────────────────────────────┘

Do you want to place this order? [y/n]: y

⠋ Placing order on Binance Futures Testnet...

Order placed successfully!

┌────────────── Order Result ───────────────┐
│ Order ID     │ 5031845721                  │
│ Status       │ FILLED                      │
│ Executed Qty │ 0.010                       │
│ Avg Price    │ 61423.50                    │
│ Symbol       │ BTCUSDT                      │
│ Side         │ BUY                          │
│ Order Type   │ MARKET                       │
│ Timestamp    │ 2026-06-28T09:12:04+00:00    │
└─────────────────────────────────────────────┘
```

---

## Screenshots
### CLI - Market Order

![CLI Market Order](docs/screenshot-cli-market-order.png)

### CLI - Limit Order

![CLI Limit Order](docs/screenshot-cli-limit-order.png)

### Streamlit UI

![Streamlit UI](docs/screenshot-streamlit-ui.png)


---

## Troubleshooting

| Problem                                   | Likely Cause / Fix                                                            |
|--------------------------------------------|--------------------------------------------------------------------------------|
| `Configuration error: BINANCE_API_KEY...`  | `.env` missing or empty — copy `.env.example` to `.env` and fill in keys       |
| `Binance rejected the order: ...`          | Check symbol spelling, minimum quantity, and available testnet balance         |
| `Network error while contacting Binance`   | Check your internet connection; the bot retries automatically up to 3 times    |
| Order stuck at `NEW` status (LIMIT order)  | Expected — the limit price hasn't been matched yet on the order book           |
| `ModuleNotFoundError: binance`             | Run `pip install -r requirements.txt` inside your virtual environment          |
| Streamlit UI shows a configuration error   | Make sure you run `streamlit run streamlit_app.py` from the project root       |

Logs for every request/response/error are always available in `logs/bot.log`
for deeper debugging.

---

## Notes on Design

- **`client.py`** only builds the authenticated Binance client — no business logic.
- **`orders.py`** contains the reusable `place_market_order` / `place_limit_order`
  functions, both delegating to a private `_place_order` to avoid duplication.
- **`validators.py`** is pure, dependency-free validation logic, reused by both
  the CLI and Streamlit UI.
- **`utils.py`** provides a generic `retry` decorator and JSON-based order
  history persistence.
- All Binance/network/validation errors are translated into a small custom
  exception hierarchy (`bot/exceptions.py`) so calling code only ever needs
  to catch `TradingBotError` subclasses — the app never crashes on
  unexpected input or connectivity issues.
