"""Streamlit UI for the trading bot.

Reuses the exact same `bot.*` modules as the CLI - no duplicated
validation or order-placement logic.

Run:
    streamlit run streamlit_app.py
"""

from __future__ import annotations

import pandas as pd
import streamlit as st

from bot.client import create_client
from bot.config import load_settings
from bot.exceptions import ConfigurationError, NetworkError, OrderExecutionError, ValidationError
from bot.logging_config import setup_logging
from bot.orders import place_limit_order, place_market_order
from bot.utils import load_order_history
from bot.validators import validate_order_input

st.set_page_config(page_title="Binance Futures Testnet Bot", page_icon="📈", layout="centered")

COMMON_SYMBOLS = ["BTCUSDT", "ETHUSDT", "BNBUSDT", "SOLUSDT", "XRPUSDT", "DOGEUSDT"]


@st.cache_resource
def get_settings():
    return load_settings()


def main() -> None:
    st.title("📈 Binance Futures Testnet Trading Bot")
    st.caption("Place MARKET or LIMIT orders on Binance USDT-M Futures Testnet.")

    try:
        settings = get_settings()
        setup_logging(settings.log_dir, settings.log_file)
    except ConfigurationError as exc:
        st.error(f"Configuration error: {exc}")
        st.stop()

    with st.form("order_form"):
        col1, col2 = st.columns(2)
        with col1:
            symbol = st.selectbox("Symbol", COMMON_SYMBOLS, index=0)
            side = st.radio("Side", ["BUY", "SELL"], horizontal=True)
        with col2:
            order_type = st.radio("Order Type", ["MARKET", "LIMIT"], horizontal=True)
            quantity = st.number_input("Quantity", min_value=0.0, step=0.001, format="%.6f")

        price = None
        if order_type == "LIMIT":
            price = st.number_input("Price", min_value=0.0, step=0.01, format="%.2f")

        submitted = st.form_submit_button("Place Order", type="primary", use_container_width=True)

    if submitted:
        try:
            order = validate_order_input(
                symbol=symbol,
                side=side,
                order_type=order_type,
                quantity=quantity,
                price=price,
            )
        except ValidationError as exc:
            st.error(f"Validation error: {exc}")
            return

        st.subheader("Order Summary")
        st.table(
            pd.DataFrame(
                [
                    {"Field": "Symbol", "Value": order["symbol"]},
                    {"Field": "Side", "Value": order["side"]},
                    {"Field": "Order Type", "Value": order["order_type"]},
                    {"Field": "Quantity", "Value": order["quantity"]},
                    {"Field": "Price", "Value": order["price"] or "Market Price"},
                ]
            ).set_index("Field")
        )

        with st.spinner("Placing order on Binance Futures Testnet..."):
            try:
                client = create_client(settings)
                if order["order_type"] == "MARKET":
                    result = place_market_order(
                        client, settings, order["symbol"], order["side"], order["quantity"]
                    )
                else:
                    result = place_limit_order(
                        client,
                        settings,
                        order["symbol"],
                        order["side"],
                        order["quantity"],
                        order["price"],
                    )
            except (ConfigurationError, NetworkError, OrderExecutionError) as exc:
                st.error(str(exc))
                return
            except Exception as exc:  # noqa: BLE001
                st.error(f"Unexpected error: {exc}")
                return

        st.success("Order placed successfully!")
        st.subheader("Order Result")
        st.table(pd.DataFrame([result]).T.rename(columns={0: "Value"}))

    st.divider()
    st.subheader("📜 Order History")
    history = load_order_history(settings.order_history_file)
    if history:
        st.dataframe(pd.DataFrame(history), use_container_width=True)
    else:
        st.info("No orders placed yet.")

    st.subheader("🪵 Latest Logs")
    try:
        with open(f"{settings.log_dir}/{settings.log_file}", "r", encoding="utf-8") as f:
            lines = f.readlines()[-20:]
        st.code("".join(lines) or "No logs yet.", language="text")
    except FileNotFoundError:
        st.info("No logs yet.")


if __name__ == "__main__":
    main()
