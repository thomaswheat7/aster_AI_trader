"""
Aster DEX REST API Client

Provides REST API functionality for Aster DEX futures trading:
- HMAC SHA256 authentication for signed endpoints
- OHLCV (candlestick) data fetching
- Funding rate data
- Price tickers and market info
- Rate limiting and error handling
"""

import hashlib
import hmac
import time
from typing import Dict, List, Optional, Any
from urllib.parse import urlencode
import aiohttp
import asyncio
from datetime import datetime

from config.settings import settings


class AsterClient:
    """Async REST client for Aster DEX Futures API."""

    BASE_URL = "https://fapi.asterdex.com"
    RECV_WINDOW = 5000  # 5 seconds for timing security

    # Timeframe mapping (Binance-compatible)
    TIMEFRAMES = {
        "1m": "1m",
        "3m": "3m",
        "5m": "5m",
        "15m": "15m",
        "30m": "30m",
        "1h": "1h",
        "2h": "2h",
        "4h": "4h",
        "6h": "6h",
        "8h": "8h",
        "12h": "12h",
        "1d": "1d",
        "3d": "3d",
        "1w": "1w",
        "1M": "1M"
    }

    def __init__(self, api_key: Optional[str] = None, api_secret: Optional[str] = None):
        """
        Initialize Aster DEX client.

        Args:
            api_key: API key (defaults to settings.ASTER_API_KEY)
            api_secret: API secret (defaults to settings.ASTER_API_SECRET)
        """
        self.api_key = api_key or settings.ASTER_API_KEY
        self.api_secret = api_secret or settings.ASTER_API_SECRET
        self.session: Optional[aiohttp.ClientSession] = None

        # Rate limiting
        self._request_count = 0
        self._request_window_start = time.time()
        self._max_requests_per_minute = 2400  # Per Aster docs

    async def __aenter__(self):
        """Context manager entry."""
        self.session = aiohttp.ClientSession()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        if self.session:
            await self.session.close()

    def _get_timestamp(self) -> int:
        """Get current timestamp in milliseconds."""
        return int(time.time() * 1000)

    def _generate_signature(self, params: Dict[str, Any]) -> str:
        """
        Generate HMAC SHA256 signature for signed endpoints.

        Args:
            params: Request parameters

        Returns:
            Hex-encoded signature string
        """
        query_string = urlencode(params)
        signature = hmac.new(
            self.api_secret.encode('utf-8'),
            query_string.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()
        return signature

    async def _check_rate_limit(self):
        """Check and enforce rate limiting."""
        current_time = time.time()

        # Reset counter if minute window passed
        if current_time - self._request_window_start >= 60:
            self._request_count = 0
            self._request_window_start = current_time

        # Check if we're at limit
        if self._request_count >= self._max_requests_per_minute:
            sleep_time = 60 - (current_time - self._request_window_start)
            if sleep_time > 0:
                await asyncio.sleep(sleep_time)
                self._request_count = 0
                self._request_window_start = time.time()

        self._request_count += 1

    async def _request(
        self,
        method: str,
        endpoint: str,
        signed: bool = False,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Make HTTP request to Aster DEX API.

        Args:
            method: HTTP method (GET, POST, etc.)
            endpoint: API endpoint path
            signed: Whether endpoint requires signature
            **kwargs: Additional request parameters

        Returns:
            Response JSON as dictionary

        Raises:
            aiohttp.ClientError: On request failures
            ValueError: On API errors
        """
        if not self.session:
            raise RuntimeError("Client not initialized. Use 'async with' context manager.")

        await self._check_rate_limit()

        url = f"{self.BASE_URL}{endpoint}"
        headers = {"X-MBX-APIKEY": self.api_key}

        params = kwargs.get('params', {})

        if signed:
            params['timestamp'] = self._get_timestamp()
            params['recvWindow'] = self.RECV_WINDOW
            signature = self._generate_signature(params)
            params['signature'] = signature

        try:
            async with self.session.request(
                method,
                url,
                headers=headers,
                params=params,
                timeout=aiohttp.ClientTimeout(total=10)
            ) as response:
                # Check for rate limit headers
                if 'X-MBX-USED-WEIGHT-1M' in response.headers:
                    weight = int(response.headers['X-MBX-USED-WEIGHT-1M'])
                    if weight > self._max_requests_per_minute * 0.9:
                        # Close to limit, slow down
                        await asyncio.sleep(1)

                data = await response.json()

                if response.status == 200:
                    return data
                elif response.status == 429:
                    # Rate limited - back off exponentially
                    retry_after = int(response.headers.get('Retry-After', 60))
                    await asyncio.sleep(retry_after)
                    # Retry once
                    return await self._request(method, endpoint, signed, **kwargs)
                else:
                    error_msg = data.get('msg', 'Unknown error')
                    error_code = data.get('code', response.status)
                    raise ValueError(f"Aster API Error {error_code}: {error_msg}")

        except aiohttp.ClientError as e:
            raise RuntimeError(f"HTTP request failed: {e}")

    # ========================================
    # PUBLIC ENDPOINTS (No auth required)
    # ========================================

    async def ping(self) -> bool:
        """
        Test connectivity to API.

        Returns:
            True if successful
        """
        try:
            await self._request("GET", "/fapi/v1/ping")
            return True
        except Exception:
            return False

    async def get_server_time(self) -> int:
        """
        Get server time.

        Returns:
            Server timestamp in milliseconds
        """
        response = await self._request("GET", "/fapi/v1/time")
        return response['serverTime']

    async def get_exchange_info(self) -> Dict[str, Any]:
        """
        Get exchange trading rules and symbol information.

        Returns:
            Exchange information including symbols, filters, rate limits
        """
        return await self._request("GET", "/fapi/v1/exchangeInfo")

    async def get_klines(
        self,
        symbol: str,
        interval: str = "5m",
        limit: int = 500,
        start_time: Optional[int] = None,
        end_time: Optional[int] = None
    ) -> List[List]:
        """
        Get candlestick/OHLCV data.

        Args:
            symbol: Trading pair symbol (e.g., "BTCUSDT")
            interval: Timeframe (1m, 5m, 15m, 1h, 4h, 1d, etc.)
            limit: Number of candles to fetch (default 500, max 1500)
            start_time: Start timestamp in ms (optional)
            end_time: End timestamp in ms (optional)

        Returns:
            List of candles, each as:
            [
                open_time (ms),
                open (str),
                high (str),
                low (str),
                close (str),
                volume (str),
                close_time (ms),
                quote_asset_volume (str),
                number_of_trades (int),
                taker_buy_base_volume (str),
                taker_buy_quote_volume (str),
                ignore (str)
            ]
        """
        if interval not in self.TIMEFRAMES:
            raise ValueError(f"Invalid interval: {interval}. Must be one of {list(self.TIMEFRAMES.keys())}")

        params = {
            "symbol": symbol.upper(),
            "interval": interval,
            "limit": min(limit, 1500)  # Max limit
        }

        if start_time:
            params['startTime'] = start_time
        if end_time:
            params['endTime'] = end_time

        return await self._request("GET", "/fapi/v1/klines", params=params)

    async def get_ticker_price(self, symbol: Optional[str] = None) -> Dict[str, Any]:
        """
        Get latest price ticker.

        Args:
            symbol: Trading pair (optional, returns all if None)

        Returns:
            Price ticker data with symbol and price
        """
        params = {}
        if symbol:
            params['symbol'] = symbol.upper()

        return await self._request("GET", "/fapi/v1/ticker/price", params=params)

    async def get_ticker_24h(self, symbol: Optional[str] = None) -> Dict[str, Any]:
        """
        Get 24-hour ticker price change statistics.

        Args:
            symbol: Trading pair (optional, returns all if None)

        Returns:
            24h statistics including price change, volume, high, low
        """
        params = {}
        if symbol:
            params['symbol'] = symbol.upper()

        return await self._request("GET", "/fapi/v1/ticker/24hr", params=params)

    async def get_funding_rate(
        self,
        symbol: Optional[str] = None,
        start_time: Optional[int] = None,
        end_time: Optional[int] = None,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """
        Get funding rate history.

        Args:
            symbol: Trading pair (optional, returns all if None)
            start_time: Start timestamp in ms (optional)
            end_time: End timestamp in ms (optional)
            limit: Number of records (default 100, max 1000)

        Returns:
            List of funding rate records:
            [
                {
                    "symbol": "BTCUSDT",
                    "fundingRate": "0.00010000",
                    "fundingTime": 1570608000000
                },
                ...
            ]
        """
        params = {
            "limit": min(limit, 1000)
        }

        if symbol:
            params['symbol'] = symbol.upper()
        if start_time:
            params['startTime'] = start_time
        if end_time:
            params['endTime'] = end_time

        return await self._request("GET", "/fapi/v1/fundingRate", params=params)

    async def get_mark_price(self, symbol: Optional[str] = None) -> Dict[str, Any]:
        """
        Get mark price and funding rate.

        Args:
            symbol: Trading pair (optional, returns all if None)

        Returns:
            Mark price data including current funding rate
        """
        params = {}
        if symbol:
            params['symbol'] = symbol.upper()

        return await self._request("GET", "/fapi/v1/premiumIndex", params=params)

    # ========================================
    # SIGNED ENDPOINTS (Require auth)
    # ========================================

    async def get_account_balance(self) -> List[Dict[str, Any]]:
        """
        Get futures account balance (requires authentication).

        Returns:
            List of account balances by asset
        """
        return await self._request("GET", "/fapi/v2/balance", signed=True)

    async def get_position_info(self, symbol: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Get current position information (requires authentication).

        Args:
            symbol: Trading pair (optional, returns all if None)

        Returns:
            List of position information
        """
        params = {}
        if symbol:
            params['symbol'] = symbol.upper()

        return await self._request("GET", "/fapi/v2/positionRisk", signed=True, params=params)

    # ========================================
    # TRADING ENDPOINTS
    # ========================================

    async def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: Optional[float] = None,
        price: Optional[float] = None,
        time_in_force: str = "GTC",
        stop_price: Optional[float] = None,
        close_position: bool = False,
        reduce_only: bool = False,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Place a new order (requires authentication).

        Args:
            symbol: Trading pair (e.g., "BTCUSDT")
            side: "BUY" or "SELL"
            order_type: "LIMIT", "MARKET", "STOP", "STOP_MARKET", "TAKE_PROFIT", "TAKE_PROFIT_MARKET"
            quantity: Order quantity (required unless close_position=True)
            price: Order price (required for LIMIT orders)
            time_in_force: "GTC" (Good Till Cancel), "IOC" (Immediate or Cancel), "FOK" (Fill or Kill)
            stop_price: Stop price for STOP/TAKE_PROFIT orders
            close_position: Close all positions (for MARKET orders)
            reduce_only: Only reduce position size
            **kwargs: Additional parameters (e.g., newClientOrderId, workingType)

        Returns:
            Order response with orderId, status, etc.
        """
        params = {
            "symbol": symbol.upper(),
            "side": side.upper(),
            "type": order_type.upper(),
        }

        if quantity is not None:
            params["quantity"] = str(quantity)

        if price is not None:
            params["price"] = str(price)

        if stop_price is not None:
            params["stopPrice"] = str(stop_price)

        if time_in_force and order_type.upper() in ["LIMIT", "STOP", "TAKE_PROFIT"]:
            params["timeInForce"] = time_in_force

        if close_position:
            params["closePosition"] = "true"

        if reduce_only:
            params["reduceOnly"] = "true"

        # Add any additional parameters
        params.update(kwargs)

        return await self._request("POST", "/fapi/v1/order", signed=True, params=params)

    async def cancel_order(
        self,
        symbol: str,
        order_id: Optional[int] = None,
        orig_client_order_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Cancel an active order (requires authentication).

        Args:
            symbol: Trading pair
            order_id: Order ID (either this or orig_client_order_id required)
            orig_client_order_id: Original client order ID

        Returns:
            Cancellation response
        """
        if not order_id and not orig_client_order_id:
            raise ValueError("Either order_id or orig_client_order_id must be provided")

        params = {"symbol": symbol.upper()}

        if order_id:
            params["orderId"] = order_id
        if orig_client_order_id:
            params["origClientOrderId"] = orig_client_order_id

        return await self._request("DELETE", "/fapi/v1/order", signed=True, params=params)

    async def cancel_all_orders(self, symbol: str) -> Dict[str, Any]:
        """
        Cancel all open orders for a symbol (requires authentication).

        Args:
            symbol: Trading pair

        Returns:
            Cancellation response
        """
        params = {"symbol": symbol.upper()}
        return await self._request("DELETE", "/fapi/v1/allOpenOrders", signed=True, params=params)

    async def get_order_status(
        self,
        symbol: str,
        order_id: Optional[int] = None,
        orig_client_order_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Query order status (requires authentication).

        Args:
            symbol: Trading pair
            order_id: Order ID (either this or orig_client_order_id required)
            orig_client_order_id: Original client order ID

        Returns:
            Order status information
        """
        if not order_id and not orig_client_order_id:
            raise ValueError("Either order_id or orig_client_order_id must be provided")

        params = {"symbol": symbol.upper()}

        if order_id:
            params["orderId"] = order_id
        if orig_client_order_id:
            params["origClientOrderId"] = orig_client_order_id

        return await self._request("GET", "/fapi/v1/order", signed=True, params=params)

    async def get_open_orders(self, symbol: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Get all open orders (requires authentication).

        Args:
            symbol: Trading pair (optional, returns all if None)

        Returns:
            List of open orders
        """
        params = {}
        if symbol:
            params["symbol"] = symbol.upper()

        return await self._request("GET", "/fapi/v1/openOrders", signed=True, params=params)

    async def change_leverage(self, symbol: str, leverage: int) -> Dict[str, Any]:
        """
        Change leverage for a symbol (requires authentication).

        Args:
            symbol: Trading pair
            leverage: Leverage level (1-125)

        Returns:
            Leverage change response
        """
        params = {
            "symbol": symbol.upper(),
            "leverage": leverage
        }
        return await self._request("POST", "/fapi/v1/leverage", signed=True, params=params)

    async def change_margin_type(self, symbol: str, margin_type: str) -> Dict[str, Any]:
        """
        Change margin type for a symbol (requires authentication).

        Args:
            symbol: Trading pair
            margin_type: "ISOLATED" or "CROSSED"

        Returns:
            Margin type change response
        """
        params = {
            "symbol": symbol.upper(),
            "marginType": margin_type.upper()
        }
        return await self._request("POST", "/fapi/v1/marginType", signed=True, params=params)

    # ========================================
    # CONVENIENCE METHODS
    # ========================================

    async def get_ohlcv_dataframe(
        self,
        symbol: str,
        interval: str = "5m",
        limit: int = 500
    ) -> List[Dict[str, Any]]:
        """
        Get OHLCV data as list of dictionaries (easier to work with).

        Args:
            symbol: Trading pair
            interval: Timeframe
            limit: Number of candles

        Returns:
            List of candle dictionaries with keys:
            timestamp, open, high, low, close, volume
        """
        klines = await self.get_klines(symbol, interval, limit)

        return [
            {
                "timestamp": k[0],
                "open": float(k[1]),
                "high": float(k[2]),
                "low": float(k[3]),
                "close": float(k[4]),
                "volume": float(k[5]),
                "close_time": k[6],
                "quote_volume": float(k[7]),
                "trades": k[8],
                "taker_buy_base": float(k[9]),
                "taker_buy_quote": float(k[10])
            }
            for k in klines
        ]

    async def get_current_funding_rate(self, symbol: str) -> float:
        """
        Get current (most recent) funding rate for a symbol.

        Args:
            symbol: Trading pair

        Returns:
            Current funding rate as float
        """
        rates = await self.get_funding_rate(symbol=symbol, limit=1)
        if rates:
            return float(rates[0]['fundingRate'])
        return 0.0

    async def get_current_price(self, symbol: str) -> float:
        """
        Get current price for a symbol.

        Args:
            symbol: Trading pair

        Returns:
            Current price as float
        """
        ticker = await self.get_ticker_price(symbol=symbol)
        return float(ticker['price'])


# ========================================
# CONVENIENCE FUNCTIONS
# ========================================

async def test_connection() -> bool:
    """Test basic connectivity to Aster DEX."""
    async with AsterClient() as client:
        return await client.ping()


async def get_supported_pairs() -> List[str]:
    """Get list of all trading pairs available on Aster DEX."""
    async with AsterClient() as client:
        info = await client.get_exchange_info()
        symbols = [s['symbol'] for s in info.get('symbols', [])]
        return symbols
