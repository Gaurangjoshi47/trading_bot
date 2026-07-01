"""Application entry point.

Run:
    python main.py market
    python main.py limit
    python main.py menu
    python main.py history
"""

from __future__ import annotations

from bot.cli import app

if __name__ == "__main__":
    app()
