"""Interactive Typer + Rich CLI for the trading bot.

All validation and business logic live in `validators.py` / `orders.py`.
This module is only responsible for presenting menus, collecting input,
and rendering results.
"""

from __future__ import annotations

import time
from typing import Optional

import typer
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Confirm, FloatPrompt, Prompt
from rich.table import Table

from bot.client import create_client
from bot.config import load_settings
from bot.exceptions import ConfigurationError, NetworkError, OrderExecutionError, ValidationError
from bot.logging_config import setup_logging
from bot.orders import place_limit_order, place_market_order
from bot.utils import load_order_history
from bot.validators import validate_order_input

app = typer.Typer(help="Binance Futures Testnet Trading Bot")
console = Console()


def _banner() -> None:
    console.print(
        Panel.fit(
            "[bold cyan]Binance Futures Trading Bot[/bold cyan]\n[dim]USDT-M Futures Testnet[/dim]",
            border_style="cyan",
        )
    )


def _order_summary_table(order: dict) -> Table:
    table = Table(title="Order Summary", show_header=True, header_style="bold magenta")
    table.add_column("Field")
    table.add_column("Value")
    table.add_row("Symbol", order["symbol"])
    table.add_row("Side", order["side"])
    table.add_row("Order Type", order["order_type"])
    table.add_row("Quantity", str(order["quantity"]))
    table.add_row("Price", str(order["price"]) if order["price"] is not None else "Market Price")
    return table


def _order_result_table(result: dict) -> Table:
    table = Table(title="Order Result", show_header=True, header_style="bold green")
    table.add_column("Field")
    table.add_column("Value")
    table.add_row("Order ID", str(result.get("order_id")))
    table.add_row("Status", str(result.get("status")))
    table.add_row("Executed Qty", str(result.get("executed_qty")))
    table.add_row("Avg Price", str(result.get("avg_price")))
    table.add_row("Symbol", str(result.get("symbol")))
    table.add_row("Side", str(result.get("side")))
    table.add_row("Order Type", str(result.get("order_type")))
    table.add_row("Timestamp", str(result.get("timestamp")))
    return table


def _collect_order_input(order_type: str) -> Optional[dict]:
    """Prompt the user for order fields, validating as we go."""
    try:
        symbol = Prompt.ask("Symbol (e.g. BTCUSDT)")
        side = Prompt.ask("Side", choices=["BUY", "SELL"], default="BUY")
        quantity = FloatPrompt.ask("Quantity")
        price = None
        if order_type == "LIMIT":
            price = FloatPrompt.ask("Price")

        return validate_order_input(
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
        )
    except ValidationError as exc:
        console.print(f"[bold red]Validation error:[/bold red] {exc}")
        return None


def _execute_order(order_type: str) -> None:
    order = _collect_order_input(order_type)
    if order is None:
        return

    console.print(_order_summary_table(order))

    if not Confirm.ask("Do you want to place this order?"):
        console.print("[yellow]Order cancelled.[/yellow]")
        return

    try:
        settings = load_settings()
    except ConfigurationError as exc:
        console.print(f"[bold red]Configuration error:[/bold red] {exc}")
        return

    setup_logging(settings.log_dir, settings.log_file)

    try:
        with console.status("[bold cyan]Placing order on Binance Futures Testnet...", spinner="dots"):
            client = create_client(settings)
            if order_type == "MARKET":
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
    except ConfigurationError as exc:
        console.print(f"[bold red]Configuration error:[/bold red] {exc}")
        return
    except NetworkError as exc:
        console.print(f"[bold red]Network error:[/bold red] {exc}")
        return
    except OrderExecutionError as exc:
        console.print(f"[bold red]Order failed:[/bold red] {exc}")
        return
    except Exception as exc:  # noqa: BLE001 - final safety net, app must never crash
        console.print(f"[bold red]Unexpected error:[/bold red] {exc}")
        return

    console.print("[bold green]Order placed successfully![/bold green]")
    console.print(_order_result_table(result))


@app.command()
def market() -> None:
    """Place a MARKET order (interactive)."""
    _banner()
    _execute_order("MARKET")


@app.command()
def limit() -> None:
    """Place a LIMIT order (interactive)."""
    _banner()
    _execute_order("LIMIT")


@app.command()
def history() -> None:
    """Show locally stored order history."""
    try:
        settings = load_settings()
    except ConfigurationError as exc:
        console.print(f"[bold red]Configuration error:[/bold red] {exc}")
        raise typer.Exit(code=1)

    records = load_order_history(settings.order_history_file)
    if not records:
        console.print("[yellow]No order history found yet.[/yellow]")
        return

    table = Table(title="Order History", show_header=True, header_style="bold magenta")
    for col in ["Order ID", "Symbol", "Side", "Type", "Status", "Qty", "Avg Price", "Timestamp"]:
        table.add_column(col)
    for r in records:
        table.add_row(
            str(r.get("order_id")),
            str(r.get("symbol")),
            str(r.get("side")),
            str(r.get("order_type")),
            str(r.get("status")),
            str(r.get("executed_qty")),
            str(r.get("avg_price")),
            str(r.get("timestamp")),
        )
    console.print(table)


@app.command()
def menu() -> None:
    """Launch the interactive text menu (Market / Limit / Exit)."""
    _banner()
    while True:
        console.print(
            "\n[bold]==============================[/bold]\n"
            "  1. Market Order\n"
            "  2. Limit Order\n"
            "  3. View History\n"
            "  4. Exit\n"
            "[bold]==============================[/bold]"
        )
        choice = Prompt.ask("Select an option", choices=["1", "2", "3", "4"], default="4")

        if choice == "1":
            _execute_order("MARKET")
        elif choice == "2":
            _execute_order("LIMIT")
        elif choice == "3":
            history()
        else:
            console.print("[cyan]Goodbye![/cyan]")
            break

        time.sleep(0.3)


if __name__ == "__main__":
    app()
