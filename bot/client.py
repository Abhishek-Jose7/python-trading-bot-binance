"""
Binance Futures Testnet REST client.

Handles authentication (HMAC-SHA256 signatures), timestamping, and
low-level HTTP communication.  All public methods return the parsed
JSON response or raise a BinanceAPIError / NetworkError.
"""

import hashlib
import hmac
import logging
import time
import urllib.parse
from typing import Any, Dict, Optional

import requests

from .logging_config import setup_logging

# ── Module-level logger ───────────────────────────────────────────────────────
setup_logging()
logger = logging.getLogger("trading_bot.client")

# ── Constants ─────────────────────────────────────────────────────────────────
TESTNET_BASE_URL = "https://testnet.binancefuture.com"
DEFAULT_TIMEOUT = 10   # seconds


# ── Custom exceptions ─────────────────────────────────────────────────────────
class BinanceAPIError(Exception):
    """Raised when the Binance API returns an error payload."""

    def __init__(self, code: int, message: str):
        self.code = code
        self.message = message
        super().__init__(f"Binance API Error {code}: {message}")


class NetworkError(Exception):
    """Raised on connection-level failures (timeouts, DNS, etc.)."""


# ── Client ────────────────────────────────────────────────────────────────────
class BinanceFuturesClient:
    """
    Thin wrapper around the Binance USDT-M Futures Testnet REST API.

    Usage::

        client = BinanceFuturesClient(api_key="...", api_secret="...")
        resp = client.place_order(symbol="BTCUSDT", side="BUY",
                                  order_type="MARKET", quantity="0.001")
    """

    def __init__(
        self,
        api_key: str,
        api_secret: str,
        base_url: str = TESTNET_BASE_URL,
        timeout: int = DEFAULT_TIMEOUT,
    ):
        if not api_key or not api_secret:
            raise ValueError("api_key and api_secret must not be empty.")
        self.api_key = api_key
        self.api_secret = api_secret
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

        self._session = requests.Session()
        self._session.headers.update(
            {
                "X-MBX-APIKEY": self.api_key,
                "Content-Type": "application/x-www-form-urlencoded",
            }
        )

    # ── Private helpers ───────────────────────────────────────────────────────

    def _timestamp(self) -> int:
        """Current UTC timestamp in milliseconds."""
        return int(time.time() * 1000)

    def _sign(self, params: Dict[str, Any]) -> str:
        """Return the HMAC-SHA256 signature for the given query-string params."""
        query = urllib.parse.urlencode(params)
        signature = hmac.new(
            self.api_secret.encode("utf-8"),
            query.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        logger.debug("Generated signature for params: %s", list(params.keys()))
        return signature

    def _request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict[str, Any]] = None,
        signed: bool = True,
    ) -> Any:
        """
        Execute an HTTP request against the Binance REST API.

        Args:
            method:   HTTP method ("GET" or "POST").
            endpoint: API path, e.g. "/fapi/v1/order".
            params:   Query / body parameters.
            signed:   Whether to add timestamp + signature.

        Returns:
            Parsed JSON response.

        Raises:
            BinanceAPIError: API returned an error body.
            NetworkError:    Connection / timeout failure.
        """
        params = params or {}
        if signed:
            params["timestamp"] = self._timestamp()
            params["signature"] = self._sign(params)

        url = f"{self.base_url}{endpoint}"
        logger.info("→ %s %s | params: %s", method.upper(), endpoint, {k: v for k, v in params.items() if k != "signature"})

        try:
            if method.upper() == "GET":
                response = self._session.get(url, params=params, timeout=self.timeout)
            elif method.upper() == "POST":
                response = self._session.post(url, data=params, timeout=self.timeout)
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")
        except requests.exceptions.Timeout as exc:
            logger.error("Request timed out: %s", exc)
            raise NetworkError(f"Request to {url} timed out after {self.timeout}s.") from exc
        except requests.exceptions.ConnectionError as exc:
            logger.error("Connection error: %s", exc)
            raise NetworkError(f"Could not connect to {url}. Check your internet connection.") from exc
        except requests.exceptions.RequestException as exc:
            logger.error("Unexpected request error: %s", exc)
            raise NetworkError(f"Unexpected network error: {exc}") from exc

        logger.info("← HTTP %s from %s", response.status_code, endpoint)

        try:
            data = response.json()
        except ValueError:
            logger.error("Non-JSON response body: %s", response.text[:500])
            raise BinanceAPIError(-1, f"Non-JSON response (HTTP {response.status_code}): {response.text[:200]}")

        # Binance error responses have a "code" field with a negative integer
        if isinstance(data, dict) and "code" in data and int(data["code"]) < 0:
            logger.error("API error response: %s", data)
            raise BinanceAPIError(int(data["code"]), data.get("msg", "Unknown error"))

        logger.debug("Response payload: %s", data)
        return data

    # ── Public API methods ────────────────────────────────────────────────────

    def get_exchange_info(self) -> Dict:
        """Fetch exchange trading rules and symbol information."""
        return self._request("GET", "/fapi/v1/exchangeInfo", signed=False)

    def get_account(self) -> Dict:
        """Fetch account balances and position information."""
        return self._request("GET", "/fapi/v2/account")

    def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: str,
        price: Optional[str] = None,
        stop_price: Optional[str] = None,
        time_in_force: str = "GTC",
    ) -> Dict:
        """
        Place a new futures order.

        Args:
            symbol:        Trading pair, e.g. "BTCUSDT".
            side:          "BUY" or "SELL".
            order_type:    "MARKET", "LIMIT", or "STOP_MARKET".
            quantity:      Amount of base asset.
            price:         Limit price (required for LIMIT orders).
            stop_price:    Stop trigger price (required for STOP_MARKET).
            time_in_force: "GTC", "IOC", or "FOK" (LIMIT orders only).

        Returns:
            Order response dictionary from Binance.
        """
        params: Dict[str, Any] = {
            "symbol": symbol.upper(),
            "side": side.upper(),
            "type": order_type.upper(),
            "quantity": str(quantity),
        }

        if order_type.upper() == "LIMIT":
            if not price:
                raise ValueError("price is required for LIMIT orders.")
            params["price"] = str(price)
            params["timeInForce"] = time_in_force

        if order_type.upper() == "STOP_MARKET":
            if not stop_price:
                raise ValueError("stop_price is required for STOP_MARKET orders.")
            params["stopPrice"] = str(stop_price)

        return self._request("POST", "/fapi/v1/order", params=params)

    def cancel_order(self, symbol: str, order_id: int) -> Dict:
        """Cancel an open order by orderId."""
        params = {"symbol": symbol.upper(), "orderId": order_id}
        return self._request("DELETE", "/fapi/v1/order", params=params)

    def get_order(self, symbol: str, order_id: int) -> Dict:
        """Query the status of an order."""
        params = {"symbol": symbol.upper(), "orderId": order_id}
        return self._request("GET", "/fapi/v1/order", params=params)

    def get_open_orders(self, symbol: Optional[str] = None) -> list:
        """Return all open orders, optionally filtered by symbol."""
        params: Dict[str, Any] = {}
        if symbol:
            params["symbol"] = symbol.upper()
        return self._request("GET", "/fapi/v1/openOrders", params=params)
