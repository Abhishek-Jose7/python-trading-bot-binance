#!/usr/bin/env python3
"""
CLI entry point for the Binance Futures Testnet Trading Bot.

Usage examples
--------------
# Market BUY
python cli.py place --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

# Limit SELL
python cli.py place --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.01 --price 3500

# Stop-Market BUY (bonus order type)
python cli.py place --symbol BTCUSDT --side BUY --type STOP_MARKET --quantity 0.001 --stop-price 95000

# Account info
python cli.py account

# Open orders
python cli.py open-orders --symbol BTCUSDT
"""

import argparse
import json
import logging
import os
import sys
from typing import Optional

from dotenv import load_dotenv

from bot.client import BinanceFuturesClient, BinanceAPIError, NetworkError
from bot.logging_config import setup_logging
from bot.orders import place_order

# ── Bootstrap ─────────────────────────────────────────────────────────────────
load_dotenv()
setup_logging()
logger = logging.getLogger("trading_bot.cli")


# ── Helpers ───────────────────────────────────────────────────────────────────

BOLD = "\033[1m"
GREEN = "\033[92m"
RED = "\033[91m"
CYAN = "\033[96m"
YELLOW = "\033[93m"
RESET = "\033[0m"

def _color(text: str, code: str) -> str:
    """Wrap text in an ANSI colour code (disabled when not a TTY)."""
    if sys.stdout.isatty():
        return f"{code}{text}{RESET}"
    return text


def _print_section(title: str, data: dict) -> None:
    """Pretty-print a labelled section of key/value pairs."""
    print(f"\n{_color(f'  {title}', BOLD + CYAN)}")
    print("  " + "─" * 44)
    for key, value in data.items():
        print(f"  {_color(str(key) + ':', BOLD):<30} {value}")


def _load_client() -> BinanceFuturesClient:
    """
    Read API credentials from environment variables and return a client.
    Credentials are loaded from .env (via python-dotenv) or the shell environment.
    """
    api_key = os.getenv("BINANCE_API_KEY", "").strip()
    api_secret = os.getenv("BINANCE_API_SECRET", "").strip()

    if not api_key or not api_secret:
        print(
            _color(
                "\n  ERROR: BINANCE_API_KEY and BINANCE_API_SECRET must be set.\n"
                "  Create a .env file in the project root:\n\n"
                "      BINANCE_API_KEY=your_key_here\n"
                "      BINANCE_API_SECRET=your_secret_here\n",
                RED,
            )
        )
        logger.error("API credentials not found in environment.")
        sys.exit(1)

    logger.info("Loaded API credentials from environment.")
    return BinanceFuturesClient(api_key=api_key, api_secret=api_secret)


# ── Sub-command handlers ──────────────────────────────────────────────────────

def cmd_place(args: argparse.Namespace) -> None:
    """Handle the 'place' sub-command."""
    print(_color("\n  ╔══════════════════════════════════════════════╗", CYAN))
    print(_color("  ║        Binance Futures Testnet Bot           ║", CYAN))
    print(_color("  ╚══════════════════════════════════════════════╝", CYAN))

    # ── Show order summary ────────────────────────────────────────────────────
    summary = {
        "Symbol": args.symbol.upper(),
        "Side": args.side.upper(),
        "Order Type": args.type.upper(),
        "Quantity": args.quantity,
    }
    if args.price:
        summary["Price"] = args.price
    if args.stop_price:
        summary["Stop Price"] = args.stop_price

    _print_section("Order Request", summary)

    logger.info("CLI order request: %s", summary)

    # ── Load client & place order ─────────────────────────────────────────────
    client = _load_client()
    result = place_order(
        client=client,
        symbol=args.symbol,
        side=args.side,
        order_type=args.type,
        quantity=args.quantity,
        price=args.price,
        stop_price=args.stop_price,
    )

    # ── Display result ────────────────────────────────────────────────────────
    if result.success:
        _print_section("Order Response", result.to_display_dict())
        print(
            "\n  " + _color("✓  Order placed successfully!", GREEN + BOLD) + "\n"
        )
        logger.info("Order placed: %s", result.to_display_dict())
    else:
        _print_section(
            "Error Details",
            {
                "Code": result.error_code or "N/A",
                "Message": result.error_message or "Unknown error",
            },
        )
        print("\n  " + _color("✗  Order failed. See details above.", RED + BOLD) + "\n")
        logger.error(
            "Order failed | code=%s msg=%s",
            result.error_code,
            result.error_message,
        )
        sys.exit(1)


def cmd_account(args: argparse.Namespace) -> None:
    """Handle the 'account' sub-command."""
    client = _load_client()
    print(_color("\n  Fetching account information …\n", CYAN))
    try:
        data = client.get_account()
        balances = [
            a for a in data.get("assets", []) if float(a.get("walletBalance", 0)) > 0
        ]
        if balances:
            print(_color("  Non-zero Balances:", BOLD + CYAN))
            print("  " + "─" * 44)
            for asset in balances:
                print(
                    f"  {_color(asset['asset'] + ':', BOLD):<30} "
                    f"wallet={asset['walletBalance']}  "
                    f"available={asset['availableBalance']}"
                )
        else:
            print("  No funded assets found.")
        print()
    except (BinanceAPIError, NetworkError) as exc:
        print(_color(f"\n  ERROR: {exc}\n", RED))
        logger.error("account command failed: %s", exc)
        sys.exit(1)


def cmd_open_orders(args: argparse.Namespace) -> None:
    """Handle the 'open-orders' sub-command."""
    client = _load_client()
    symbol_label = args.symbol.upper() if args.symbol else "ALL"
    print(_color(f"\n  Fetching open orders for {symbol_label} …\n", CYAN))
    try:
        orders = client.get_open_orders(symbol=args.symbol)
        if not orders:
            print("  No open orders found.\n")
            return
        for order in orders:
            _print_section(
                f"Order #{order.get('orderId')}",
                {
                    "Symbol": order.get("symbol"),
                    "Side": order.get("side"),
                    "Type": order.get("type"),
                    "Status": order.get("status"),
                    "Price": order.get("price"),
                    "Quantity": order.get("origQty"),
                    "Executed Qty": order.get("executedQty"),
                },
            )
        print()
    except (BinanceAPIError, NetworkError) as exc:
        print(_color(f"\n  ERROR: {exc}\n", RED))
        logger.error("open-orders command failed: %s", exc)
        sys.exit(1)


# ── Argument parser ───────────────────────────────────────────────────────────

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description="Binance Futures Testnet Trading Bot",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python cli.py place --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
  python cli.py place --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.01 --price 3500
  python cli.py place --symbol BTCUSDT --side BUY --type STOP_MARKET --quantity 0.001 --stop-price 95000
  python cli.py account
  python cli.py open-orders --symbol BTCUSDT
        """,
    )

    sub = parser.add_subparsers(dest="command", required=True, title="commands")

    # ── place ────────────────────────────────────────────────────────────────
    place_p = sub.add_parser("place", help="Place a new order on Binance Futures Testnet")
    place_p.add_argument(
        "--symbol", "-s",
        required=True,
        metavar="SYMBOL",
        help="Trading pair, e.g. BTCUSDT",
    )
    place_p.add_argument(
        "--side",
        required=True,
        choices=["BUY", "SELL", "buy", "sell"],
        metavar="SIDE",
        help="Order side: BUY or SELL",
    )
    place_p.add_argument(
        "--type", "-t",
        required=True,
        dest="type",
        choices=["MARKET", "LIMIT", "STOP_MARKET", "market", "limit", "stop_market"],
        metavar="TYPE",
        help="Order type: MARKET | LIMIT | STOP_MARKET",
    )
    place_p.add_argument(
        "--quantity", "-q",
        required=True,
        metavar="QTY",
        help="Quantity of the base asset",
    )
    place_p.add_argument(
        "--price", "-p",
        default=None,
        metavar="PRICE",
        help="Limit price (required for LIMIT orders)",
    )
    place_p.add_argument(
        "--stop-price",
        default=None,
        metavar="STOP_PRICE",
        help="Stop trigger price (required for STOP_MARKET orders)",
    )
    place_p.set_defaults(func=cmd_place)

    # ── account ───────────────────────────────────────────────────────────────
    acc_p = sub.add_parser("account", help="Show account balances")
    acc_p.set_defaults(func=cmd_account)

    # ── open-orders ───────────────────────────────────────────────────────────
    oo_p = sub.add_parser("open-orders", help="List open orders")
    oo_p.add_argument(
        "--symbol", "-s",
        default=None,
        metavar="SYMBOL",
        help="Filter by symbol (optional)",
    )
    oo_p.set_defaults(func=cmd_open_orders)

    return parser


# ── Main ──────────────────────────────────────────────────────────────────────

def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
