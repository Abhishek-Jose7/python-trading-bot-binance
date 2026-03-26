"""
Input validation for trading bot parameters.
All validation functions raise ValueError with descriptive messages on failure.
"""

from decimal import Decimal, InvalidOperation
from typing import Optional


VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP_MARKET"}


def validate_symbol(symbol: str) -> str:
    """
    Validate and normalise a trading pair symbol.

    Rules:
      - Must be a non-empty string of letters/digits.
      - Returned in upper-case.
    """
    if not symbol or not isinstance(symbol, str):
        raise ValueError("Symbol must be a non-empty string (e.g. BTCUSDT).")
    cleaned = symbol.strip().upper()
    if not cleaned.isalnum():
        raise ValueError(
            f"Symbol '{symbol}' contains invalid characters. "
            "Use only letters and digits (e.g. BTCUSDT)."
        )
    return cleaned


def validate_side(side: str) -> str:
    """Validate order side.  Must be BUY or SELL (case-insensitive)."""
    if not side:
        raise ValueError("Side is required. Choose BUY or SELL.")
    upper = side.strip().upper()
    if upper not in VALID_SIDES:
        raise ValueError(
            f"Invalid side '{side}'. Allowed values: {', '.join(sorted(VALID_SIDES))}."
        )
    return upper


def validate_order_type(order_type: str) -> str:
    """Validate order type.  Supported: MARKET, LIMIT, STOP_MARKET."""
    if not order_type:
        raise ValueError(
            f"Order type is required. Allowed values: {', '.join(sorted(VALID_ORDER_TYPES))}."
        )
    upper = order_type.strip().upper()
    if upper not in VALID_ORDER_TYPES:
        raise ValueError(
            f"Invalid order type '{order_type}'. "
            f"Allowed values: {', '.join(sorted(VALID_ORDER_TYPES))}."
        )
    return upper


def validate_quantity(quantity: str) -> Decimal:
    """
    Validate order quantity.

    Must be a positive decimal number.  Returns a Decimal for precision.
    """
    try:
        qty = Decimal(str(quantity))
    except (InvalidOperation, TypeError):
        raise ValueError(f"Invalid quantity '{quantity}'. Must be a positive number.")
    if qty <= 0:
        raise ValueError(f"Quantity must be greater than zero. Got: {quantity}.")
    return qty


def validate_price(price: Optional[str], order_type: str) -> Optional[Decimal]:
    """
    Validate price.

    - Required for LIMIT orders.
    - Required for STOP_MARKET orders (used as stopPrice).
    - Must be None / omitted for MARKET orders.
    """
    order_type = order_type.upper()

    if order_type == "MARKET":
        if price is not None:
            raise ValueError("Price should not be provided for MARKET orders.")
        return None

    if price is None or str(price).strip() == "":
        raise ValueError(f"Price is required for {order_type} orders.")

    try:
        p = Decimal(str(price))
    except (InvalidOperation, TypeError):
        raise ValueError(f"Invalid price '{price}'. Must be a positive number.")

    if p <= 0:
        raise ValueError(f"Price must be greater than zero. Got: {price}.")

    return p


def validate_all(
    symbol: str,
    side: str,
    order_type: str,
    quantity: str,
    price: Optional[str] = None,
) -> dict:
    """
    Run all validations and return a clean parameter dictionary.

    Returns:
        {
            "symbol": str,
            "side": str,
            "order_type": str,
            "quantity": Decimal,
            "price": Decimal | None,
        }

    Raises:
        ValueError on the first validation failure encountered.
    """
    v_symbol = validate_symbol(symbol)
    v_side = validate_side(side)
    v_type = validate_order_type(order_type)
    v_qty = validate_quantity(quantity)
    v_price = validate_price(price, v_type)

    return {
        "symbol": v_symbol,
        "side": v_side,
        "order_type": v_type,
        "quantity": v_qty,
        "price": v_price,
    }
