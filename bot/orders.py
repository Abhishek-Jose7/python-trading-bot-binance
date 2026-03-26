"""
Order placement logic and response formatting.

This layer sits between the CLI and the raw Binance client.
It calls validators, delegates to the client, and returns
a structured OrderResult for display / logging.
"""

import logging
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, Optional

from .client import BinanceFuturesClient, BinanceAPIError, NetworkError
from .validators import validate_all
from .logging_config import setup_logging

setup_logging()
logger = logging.getLogger("trading_bot.orders")


# ── Result object ─────────────────────────────────────────────────────────────
@dataclass
class OrderResult:
    """Structured representation of a placed order."""

    success: bool
    # Raw response from Binance (populated on success)
    order_id: Optional[int] = None
    client_order_id: Optional[str] = None
    symbol: Optional[str] = None
    side: Optional[str] = None
    order_type: Optional[str] = None
    status: Optional[str] = None
    price: Optional[str] = None
    avg_price: Optional[str] = None
    orig_qty: Optional[str] = None
    executed_qty: Optional[str] = None
    time_in_force: Optional[str] = None
    raw: Dict[str, Any] = field(default_factory=dict)
    # Error information (populated on failure)
    error_message: Optional[str] = None
    error_code: Optional[int] = None

    def to_display_dict(self) -> Dict[str, Any]:
        """Return a human-friendly dictionary for console output."""
        if self.success:
            return {
                "Order ID": self.order_id,
                "Client Order ID": self.client_order_id,
                "Symbol": self.symbol,
                "Side": self.side,
                "Type": self.order_type,
                "Status": self.status,
                "Price": self.price or "—",
                "Avg Fill Price": self.avg_price or "—",
                "Quantity": self.orig_qty,
                "Executed Qty": self.executed_qty,
                "Time in Force": self.time_in_force or "—",
            }
        return {
            "Error Code": self.error_code or "N/A",
            "Error Message": self.error_message or "Unknown error",
        }


def _parse_response(data: Dict[str, Any]) -> OrderResult:
    """Map a raw Binance order response into an OrderResult."""
    return OrderResult(
        success=True,
        order_id=data.get("orderId"),
        client_order_id=data.get("clientOrderId"),
        symbol=data.get("symbol"),
        side=data.get("side"),
        order_type=data.get("type") or data.get("origType"),
        status=data.get("status"),
        price=data.get("price"),
        avg_price=data.get("avgPrice"),
        orig_qty=data.get("origQty"),
        executed_qty=data.get("executedQty"),
        time_in_force=data.get("timeInForce"),
        raw=data,
    )


# ── Public order function ─────────────────────────────────────────────────────
def place_order(
    client: BinanceFuturesClient,
    symbol: str,
    side: str,
    order_type: str,
    quantity: str,
    price: Optional[str] = None,
    stop_price: Optional[str] = None,
) -> OrderResult:
    """
    Validate inputs, place an order via the client, and return an OrderResult.

    Args:
        client:      Initialised BinanceFuturesClient.
        symbol:      E.g. "BTCUSDT".
        side:        "BUY" or "SELL".
        order_type:  "MARKET", "LIMIT", or "STOP_MARKET".
        quantity:    Amount of base asset as a string.
        price:       Limit price (LIMIT orders).
        stop_price:  Stop trigger price (STOP_MARKET orders).

    Returns:
        OrderResult with success=True on success, or success=False with an
        error_message on failure.
    """
    # ── 1. Validate ───────────────────────────────────────────────────────────
    try:
        # For STOP_MARKET the "price" field maps to stopPrice
        price_for_validation = stop_price if order_type.upper() == "STOP_MARKET" else price
        validated = validate_all(symbol, side, order_type, quantity, price_for_validation)
    except ValueError as exc:
        logger.warning("Validation failed: %s", exc)
        return OrderResult(success=False, error_message=str(exc))

    v_symbol = validated["symbol"]
    v_side = validated["side"]
    v_type = validated["order_type"]
    v_qty = validated["quantity"]
    v_price = validated["price"]

    logger.info(
        "Placing %s %s order | symbol=%s qty=%s price=%s",
        v_side, v_type, v_symbol, v_qty, v_price or "MARKET",
    )

    # ── 2. Submit order ───────────────────────────────────────────────────────
    try:
        raw_response = client.place_order(
            symbol=v_symbol,
            side=v_side,
            order_type=v_type,
            quantity=str(v_qty),
            price=str(v_price) if v_price and v_type == "LIMIT" else None,
            stop_price=str(v_price) if v_price and v_type == "STOP_MARKET" else None,
        )
    except BinanceAPIError as exc:
        logger.error("BinanceAPIError placing order: code=%s msg=%s", exc.code, exc.message)
        return OrderResult(
            success=False,
            error_code=exc.code,
            error_message=exc.message,
        )
    except NetworkError as exc:
        logger.error("NetworkError placing order: %s", exc)
        return OrderResult(success=False, error_message=str(exc))
    except Exception as exc:  # pylint: disable=broad-except
        logger.exception("Unexpected error placing order: %s", exc)
        return OrderResult(success=False, error_message=f"Unexpected error: {exc}")

    # ── 3. Parse & return ─────────────────────────────────────────────────────
    result = _parse_response(raw_response)
    logger.info(
        "Order placed successfully | orderId=%s status=%s executedQty=%s",
        result.order_id, result.status, result.executed_qty,
    )
    return result
