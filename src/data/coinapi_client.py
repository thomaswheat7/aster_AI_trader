"""
CoinAPI Indexes Client

Provides access to CoinAPI Indexes for volatility data:
- CAPIVIX (CoinAPI Volatility Index) - 30-day expected volatility
- VWAP (Volume-Weighted Average Price)
- PRIMKT (Principal Market Price)
- Data caching with staleness detection
- REST and WebSocket support
"""

import aiohttp
import asyncio
import time
from typing import Dict, Optional, Any, List
from datetime import datetime, timedelta
import json

from config.settings import settings
from src.utils.logger import get_logger

logger = get_logger(__name__)


class CoinAPIClient:
    """Async REST client for CoinAPI Indexes."""

    BASE_URL = "https://rest-api.indexes.coinapi.io"
    WEBSOCKET_URL = "wss://ws-api.indexes.coinapi.io"

    # Index identifiers
    INDEXES = {
        "CAPIVIX_BTC": "IDX_VOL_CAPIVIX_BTC_USD",
        "VWAP_BTC": "IDX_REFRATE_VWAP_BTC",
        "PRIMKT_BTC": "IDX_REFRATE_PRIMKT_BTC_USD",
    }

    def __init__(self, api_key: Optional[str] = None, cache_ttl: int = 60):
        """
        Initialize CoinAPI client.

        Args:
            api_key: CoinAPI API key (defaults to settings.COINAPI_API_KEY)
            cache_ttl: Cache time-to-live in seconds (default 60)
        """
        self.api_key = api_key or settings.COINAPI_API_KEY
        self.session: Optional[aiohttp.ClientSession] = None
        self.cache_ttl = cache_ttl

        # Data cache with timestamps
        self._cache: Dict[str, Dict[str, Any]] = {}
        self._last_request_time = 0
        self._min_request_interval = 1.0  # Minimum 1 second between requests

    async def __aenter__(self):
        """Context manager entry."""
        self.session = aiohttp.ClientSession()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        if self.session:
            await self.session.close()

    def _is_cache_valid(self, index_id: str) -> bool:
        """
        Check if cached data is still valid.

        Args:
            index_id: Index identifier

        Returns:
            True if cache is valid and not stale
        """
        if index_id not in self._cache:
            return False

        cache_entry = self._cache[index_id]
        cache_time = cache_entry.get('cached_at', 0)
        age = time.time() - cache_time

        return age < self.cache_ttl

    def _get_from_cache(self, index_id: str) -> Optional[Dict[str, Any]]:
        """
        Get index data from cache if valid.

        Args:
            index_id: Index identifier

        Returns:
            Cached data or None if not available/stale
        """
        if self._is_cache_valid(index_id):
            logger.debug(f"Cache hit for {index_id}")
            return self._cache[index_id]['data']
        return None

    def _add_to_cache(self, index_id: str, data: Dict[str, Any]):
        """
        Add index data to cache.

        Args:
            index_id: Index identifier
            data: Index data to cache
        """
        self._cache[index_id] = {
            'data': data,
            'cached_at': time.time()
        }
        logger.debug(f"Cached {index_id} (TTL: {self.cache_ttl}s)")

    async def _rate_limit(self):
        """Enforce minimum request interval."""
        current_time = time.time()
        time_since_last = current_time - self._last_request_time

        if time_since_last < self._min_request_interval:
            sleep_time = self._min_request_interval - time_since_last
            await asyncio.sleep(sleep_time)

        self._last_request_time = time.time()

    async def _request(self, endpoint: str) -> Dict[str, Any]:
        """
        Make HTTP request to CoinAPI.

        Args:
            endpoint: API endpoint path

        Returns:
            Response JSON

        Raises:
            RuntimeError: On request failures
            ValueError: On API errors
        """
        if not self.session:
            raise RuntimeError("Client not initialized. Use 'async with' context manager.")

        await self._rate_limit()

        url = f"{self.BASE_URL}{endpoint}"
        headers = {"Authorization": self.api_key}

        logger.debug(f"CoinAPI request: {url}")

        try:
            async with self.session.get(
                url,
                headers=headers,
                timeout=aiohttp.ClientTimeout(total=10)
            ) as response:
                # Get response text first for better error handling
                response_text = await response.text()

                if response.status == 200:
                    try:
                        data = json.loads(response_text)
                        return data
                    except json.JSONDecodeError:
                        raise ValueError(f"Invalid JSON response: {response_text[:200]}")

                elif response.status == 403:
                    # Try to parse error message
                    try:
                        error_data = json.loads(response_text)
                        error_msg = error_data.get('error', response_text)
                    except:
                        error_msg = response_text

                    raise ValueError(
                        f"CoinAPI 403 Forbidden - {error_msg}\n"
                        f"URL: {url}\n"
                        f"This index may not be available on your API plan."
                    )

                elif response.status == 404:
                    raise ValueError(
                        f"CoinAPI 404 Not Found - Index does not exist\n"
                        f"URL: {url}\n"
                        f"Check index ID: {endpoint}"
                    )

                elif response.status == 429:
                    raise ValueError("CoinAPI rate limit exceeded")

                else:
                    # Try to parse error
                    try:
                        data = json.loads(response_text)
                        error_msg = data.get('error', response_text)
                    except:
                        error_msg = response_text

                    raise ValueError(
                        f"CoinAPI Error {response.status}: {error_msg[:200]}\n"
                        f"URL: {url}"
                    )

        except aiohttp.ClientError as e:
            raise RuntimeError(f"HTTP request failed for {url}: {e}")

    # ========================================
    # PUBLIC ENDPOINTS
    # ========================================

    async def get_index_current(self, index_id: str, use_cache: bool = True) -> Dict[str, Any]:
        """
        Get current value of an index.

        Args:
            index_id: Index identifier (e.g., "IDX_CAPIVIX_BTC_USD")
            use_cache: Whether to use cached data if available

        Returns:
            Index data:
            {
                "time_coinapi": "2024-01-15T10:30:00.0000000Z",
                "value": 45.5
            }
        """
        # Check cache first
        if use_cache:
            cached = self._get_from_cache(index_id)
            if cached:
                return cached

        # Try to fetch current value from API
        endpoint = f"/v1/indexes/{index_id}/current"

        try:
            data = await self._request(endpoint)
            # Cache the result
            self._add_to_cache(index_id, data)
            return data

        except ValueError as e:
            # If current data not available (550 error), try historical data
            if "550" in str(e) or "not available now" in str(e).lower():
                logger.warning(f"Current data not available for {index_id}, fetching most recent historical data")

                # Get most recent historical value (last 1 entry)
                hist_data = await self.get_index_history(index_id, limit=1)

                if hist_data and len(hist_data) > 0:
                    # Convert historical format to current format
                    latest = hist_data[0]
                    current_format = {
                        "time_coinapi": latest.get("time_coinapi"),
                        "value": latest.get("value")
                    }
                    # Cache the result
                    self._add_to_cache(index_id, current_format)
                    logger.info(f"Using historical data for {index_id} from {current_format.get('time_coinapi')}")
                    return current_format
                else:
                    raise ValueError(f"No historical data available for {index_id}")
            else:
                # Re-raise other errors
                raise

    async def get_index_history(
        self,
        index_id: str,
        time_start: Optional[str] = None,
        time_end: Optional[str] = None,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """
        Get historical index values.

        Args:
            index_id: Index identifier
            time_start: Start time (ISO 8601 format, optional)
            time_end: End time (ISO 8601 format, optional)
            limit: Maximum number of records (default 100)

        Returns:
            List of historical index values
        """
        endpoint = f"/v1/indexes/{index_id}/history"

        params = {"limit": limit}
        if time_start:
            params['time_start'] = time_start
        if time_end:
            params['time_end'] = time_end

        # Add params to endpoint
        param_str = "&".join(f"{k}={v}" for k, v in params.items())
        endpoint = f"{endpoint}?{param_str}"

        return await self._request(endpoint)

    async def get_all_indexes(self) -> List[Dict[str, Any]]:
        """
        Get list of all available indexes.

        Returns:
            List of index metadata
        """
        return await self._request("/v1/indexes")

    # ========================================
    # CONVENIENCE METHODS FOR SPECIFIC INDEXES
    # ========================================

    async def get_capivix_btc(self, use_cache: bool = True) -> float:
        """
        Get current CAPIVIX (volatility index) for BTC.

        Args:
            use_cache: Use cached value if available

        Returns:
            CAPIVIX value (e.g., 45.5 represents 45.5% expected 30-day volatility)
        """
        data = await self.get_index_current(self.INDEXES["CAPIVIX_BTC"], use_cache)
        return float(data.get('value', 0))

    async def get_vwap_btc(self, use_cache: bool = True) -> float:
        """Get current VWAP (volume-weighted average price) for BTC."""
        data = await self.get_index_current(self.INDEXES["VWAP_BTC"], use_cache)
        return float(data.get('value', 0))

    async def get_primkt_btc(self, use_cache: bool = True) -> float:
        """Get current PRIMKT (principal market price) for BTC."""
        data = await self.get_index_current(self.INDEXES["PRIMKT_BTC"], use_cache)
        return float(data.get('value', 0))

    async def get_all_btc_indexes(self, use_cache: bool = True) -> Dict[str, float]:
        """
        Get all BTC index values (CAPIVIX, VWAP, PRIMKT).

        Returns:
            Dictionary with all BTC index values
        """
        capivix_task = self.get_capivix_btc(use_cache)
        vwap_task = self.get_vwap_btc(use_cache)
        primkt_task = self.get_primkt_btc(use_cache)

        capivix, vwap, primkt = await asyncio.gather(
            capivix_task, vwap_task, primkt_task, return_exceptions=True
        )

        return {
            "CAPIVIX": capivix if not isinstance(capivix, Exception) else None,
            "VWAP": vwap if not isinstance(vwap, Exception) else None,
            "PRIMKT": primkt if not isinstance(primkt, Exception) else None
        }

    def get_cache_age(self, index_id: str) -> Optional[float]:
        """
        Get age of cached data in seconds.

        Args:
            index_id: Index identifier

        Returns:
            Age in seconds, or None if not cached
        """
        if index_id in self._cache:
            cache_time = self._cache[index_id]['cached_at']
            return time.time() - cache_time
        return None

    def clear_cache(self, index_id: Optional[str] = None):
        """
        Clear cache.

        Args:
            index_id: Specific index to clear (clears all if None)
        """
        if index_id:
            self._cache.pop(index_id, None)
            logger.debug(f"Cleared cache for {index_id}")
        else:
            self._cache.clear()
            logger.debug("Cleared all cache")

    def get_cache_stats(self) -> Dict[str, Any]:
        """
        Get cache statistics.

        Returns:
            Dictionary with cache stats
        """
        return {
            "cached_indexes": list(self._cache.keys()),
            "cache_count": len(self._cache),
            "cache_ttl": self.cache_ttl,
            "ages": {
                idx: round(time.time() - entry['cached_at'], 2)
                for idx, entry in self._cache.items()
            }
        }


class CoinAPIWebSocket:
    """WebSocket client for CoinAPI Indexes real-time streaming."""

    WEBSOCKET_URL = "wss://ws-api.indexes.coinapi.io"
    HEARTBEAT_INTERVAL = 60  # Server sends ping every 60 seconds

    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize WebSocket client.

        Args:
            api_key: CoinAPI API key (defaults to settings.COINAPI_API_KEY)
        """
        self.api_key = api_key or settings.COINAPI_API_KEY
        self.ws: Optional[aiohttp.ClientWebSocketResponse] = None
        self.session: Optional[aiohttp.ClientSession] = None
        self.running = False
        self.subscriptions: List[str] = []

        # Callbacks
        self.on_index_update = None
        self.on_error = None
        self.on_reconnect = None

    async def connect(
        self,
        index_ids: List[str],
        heartbeat: bool = True
    ):
        """
        Connect to WebSocket and subscribe to indexes.

        Args:
            index_ids: List of index IDs to subscribe to
            heartbeat: Whether to receive heartbeat messages
        """
        self.subscriptions = index_ids
        self.running = True

        logger.info(f"Connecting to CoinAPI WebSocket: {self.WEBSOCKET_URL}")

        self.session = aiohttp.ClientSession()

        try:
            self.ws = await self.session.ws_connect(self.WEBSOCKET_URL)
            logger.info("WebSocket connected")

            # Send hello message
            hello_msg = {
                "type": "hello",
                "heartbeat": heartbeat,
                "subscribe_filter_index_id": index_ids,
                "apikey": self.api_key
            }

            await self.ws.send_json(hello_msg)
            logger.info(f"Subscribed to {len(index_ids)} indexes")

            # Start message loop
            asyncio.create_task(self._message_loop())

        except Exception as e:
            logger.error(f"WebSocket connection failed: {e}")
            await self._reconnect()

    async def _message_loop(self):
        """Main loop for receiving messages."""
        while self.running and self.ws:
            try:
                msg = await self.ws.receive()

                if msg.type == aiohttp.WSMsgType.TEXT:
                    data = json.loads(msg.data)
                    await self._handle_message(data)

                elif msg.type in (aiohttp.WSMsgType.CLOSE, aiohttp.WSMsgType.CLOSED):
                    logger.warning("WebSocket closed by server")
                    await self._reconnect()
                    break

                elif msg.type == aiohttp.WSMsgType.ERROR:
                    logger.error(f"WebSocket error: {msg}")
                    await self._reconnect()
                    break

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in message loop: {e}")
                await asyncio.sleep(1)

    async def _handle_message(self, data: Dict[str, Any]):
        """Handle incoming message."""
        msg_type = data.get('type')

        if msg_type == 'index':
            # Index value update
            if self.on_index_update:
                try:
                    await self.on_index_update(data)
                except Exception as e:
                    logger.error(f"Error in index update callback: {e}")

        elif msg_type == 'error':
            error_msg = data.get('message', 'Unknown error')
            logger.error(f"CoinAPI WebSocket error: {error_msg}")
            if self.on_error:
                await self.on_error(error_msg)

        elif msg_type == 'reconnect':
            within_seconds = data.get('within_seconds', 10)
            logger.info(f"Server requesting reconnect within {within_seconds}s")
            if self.on_reconnect:
                await self.on_reconnect(within_seconds)
            await asyncio.sleep(within_seconds)
            await self._reconnect()

        elif msg_type == 'heartbeat':
            logger.debug("Heartbeat received")

    async def _reconnect(self):
        """Reconnect to WebSocket."""
        logger.info("Reconnecting to WebSocket...")
        await self.close(reconnecting=True)
        await asyncio.sleep(2)

        try:
            await self.connect(self.subscriptions)
            logger.info("Reconnection successful")
        except Exception as e:
            logger.error(f"Reconnection failed: {e}")
            asyncio.create_task(self._reconnect())

    async def close(self, reconnecting: bool = False):
        """Close WebSocket connection."""
        if not reconnecting:
            self.running = False

        if self.ws and not self.ws.closed:
            await self.ws.close()

        if self.session and not self.session.closed:
            await self.session.close()

        if not reconnecting:
            self.session = None
        self.ws = None

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()
