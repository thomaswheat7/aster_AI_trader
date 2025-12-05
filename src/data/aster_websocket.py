"""
Aster DEX WebSocket Client

Provides real-time market data streaming:
- Candlestick/Kline streams
- Ticker streams
- Mark price streams
- Funding rate updates
- Auto-reconnect with exponential backoff
- 24-hour connection management
- Ping/pong heartbeat handling
"""

import asyncio
import json
import time
from typing import Dict, List, Optional, Callable, Any
from datetime import datetime, timedelta
import aiohttp
from aiohttp import WSMsgType

from src.utils.logger import get_logger

logger = get_logger(__name__)


class AsterWebSocket:
    """Async WebSocket client for Aster DEX Futures market data."""

    BASE_URL = "wss://fstream.asterdex.com"
    PING_INTERVAL = 60  # Send ping every 60 seconds (server expects pong within 15 min)
    MAX_RECONNECT_DELAY = 60  # Maximum delay between reconnect attempts
    CONNECTION_LIFETIME = 24 * 60 * 60  # 24 hours in seconds

    def __init__(self):
        """Initialize WebSocket client."""
        self.ws: Optional[aiohttp.ClientWebSocketResponse] = None
        self.session: Optional[aiohttp.ClientSession] = None
        self.subscriptions: List[str] = []
        self.running = False
        self.connection_start_time: Optional[float] = None

        # Callbacks for different message types
        self.callbacks: Dict[str, List[Callable]] = {}

        # Reconnection tracking
        self.reconnect_delay = 1  # Start with 1 second
        self.last_ping_time = 0
        self.last_pong_time = 0

    async def connect(self, streams: List[str]):
        """
        Connect to WebSocket and subscribe to streams.

        Args:
            streams: List of stream names to subscribe to
                     e.g., ["btcusdt@kline_5m", "ethusdt@ticker"]
        """
        self.subscriptions = streams
        self.running = True
        self.connection_start_time = time.time()

        # Build WebSocket URL
        if len(streams) == 1:
            # Single stream
            url = f"{self.BASE_URL}/ws/{streams[0]}"
        else:
            # Combined streams
            streams_param = "/".join(streams)
            url = f"{self.BASE_URL}/stream?streams={streams_param}"

        logger.info(f"Connecting to Aster WebSocket: {url}")

        self.session = aiohttp.ClientSession()

        try:
            self.ws = await self.session.ws_connect(url)
            logger.info("WebSocket connected successfully")

            # Start background tasks
            asyncio.create_task(self._heartbeat_loop())
            asyncio.create_task(self._connection_lifetime_monitor())
            asyncio.create_task(self._message_loop())

        except Exception as e:
            logger.error(f"WebSocket connection failed: {e}")
            await self._reconnect()

    async def _message_loop(self):
        """Main loop for receiving and processing messages."""
        while self.running and self.ws:
            try:
                msg = await self.ws.receive()

                if msg.type == WSMsgType.TEXT:
                    data = json.loads(msg.data)
                    await self._handle_message(data)

                elif msg.type == WSMsgType.PONG:
                    self.last_pong_time = time.time()
                    logger.debug("Received pong from server")

                elif msg.type == WSMsgType.PING:
                    await self.ws.pong()
                    logger.debug("Received ping, sent pong")

                elif msg.type in (WSMsgType.CLOSE, WSMsgType.CLOSED, WSMsgType.CLOSING):
                    logger.warning("WebSocket connection closed by server")
                    await self._reconnect()
                    break

                elif msg.type == WSMsgType.ERROR:
                    logger.error(f"WebSocket error: {msg}")
                    await self._reconnect()
                    break

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in message loop: {e}")
                await asyncio.sleep(1)

    async def _handle_message(self, data: Dict[str, Any]):
        """
        Process incoming WebSocket message.

        Args:
            data: Parsed JSON message
        """
        # Combined stream format has wrapper
        if 'stream' in data and 'data' in data:
            stream_name = data['stream']
            payload = data['data']
        else:
            # Single stream format
            stream_name = data.get('e', 'unknown')
            payload = data

        # Determine message type
        event_type = payload.get('e', 'unknown')

        # Call registered callbacks
        if event_type in self.callbacks:
            for callback in self.callbacks[event_type]:
                try:
                    await callback(payload)
                except Exception as e:
                    logger.error(f"Error in callback for {event_type}: {e}")

        # Also call generic callbacks
        if 'all' in self.callbacks:
            for callback in self.callbacks['all']:
                try:
                    await callback(payload)
                except Exception as e:
                    logger.error(f"Error in generic callback: {e}")

    async def _heartbeat_loop(self):
        """Send periodic pings to keep connection alive."""
        while self.running and self.ws:
            try:
                await asyncio.sleep(self.PING_INTERVAL)

                if self.ws and not self.ws.closed:
                    await self.ws.ping()
                    self.last_ping_time = time.time()
                    logger.debug("Sent ping to server")

                    # Check if we've received pong recently
                    if self.last_pong_time > 0:
                        pong_delay = time.time() - self.last_pong_time
                        if pong_delay > 900:  # 15 minutes
                            logger.warning(f"No pong received for {pong_delay}s, reconnecting")
                            await self._reconnect()

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in heartbeat loop: {e}")

    async def _connection_lifetime_monitor(self):
        """Monitor 24-hour connection lifetime and reconnect before disconnect."""
        while self.running:
            try:
                await asyncio.sleep(60)  # Check every minute

                if self.connection_start_time:
                    elapsed = time.time() - self.connection_start_time

                    # Reconnect 5 minutes before 24-hour mark
                    if elapsed >= (self.CONNECTION_LIFETIME - 300):
                        logger.info("Approaching 24-hour connection limit, reconnecting...")
                        await self._reconnect()

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in lifetime monitor: {e}")

    async def _reconnect(self):
        """Reconnect to WebSocket with exponential backoff."""
        logger.info(f"Reconnecting in {self.reconnect_delay} seconds...")

        await self.close(reconnecting=True)
        await asyncio.sleep(self.reconnect_delay)

        # Exponential backoff
        self.reconnect_delay = min(self.reconnect_delay * 2, self.MAX_RECONNECT_DELAY)

        try:
            await self.connect(self.subscriptions)
            # Reset delay on successful connection
            self.reconnect_delay = 1
            logger.info("Reconnection successful")
        except Exception as e:
            logger.error(f"Reconnection failed: {e}")
            # Try again
            asyncio.create_task(self._reconnect())

    def on(self, event_type: str, callback: Callable):
        """
        Register callback for specific event type.

        Args:
            event_type: Event type to listen for (e.g., 'kline', 'trade', '24hrTicker')
                       Use 'all' to receive all messages
            callback: Async function to call when event occurs
        """
        if event_type not in self.callbacks:
            self.callbacks[event_type] = []
        self.callbacks[event_type].append(callback)

    def off(self, event_type: str, callback: Optional[Callable] = None):
        """
        Unregister callback(s) for event type.

        Args:
            event_type: Event type
            callback: Specific callback to remove (removes all if None)
        """
        if event_type in self.callbacks:
            if callback:
                self.callbacks[event_type].remove(callback)
            else:
                self.callbacks[event_type] = []

    async def close(self, reconnecting: bool = False):
        """
        Close WebSocket connection.

        Args:
            reconnecting: Whether this is for reconnection (keeps running=True)
        """
        if not reconnecting:
            self.running = False

        if self.ws and not self.ws.closed:
            await self.ws.close()
            logger.info("WebSocket closed")

        if self.session and not self.session.closed:
            await self.session.close()

        self.ws = None
        if not reconnecting:
            self.session = None

    async def __aenter__(self):
        """Context manager entry."""
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        await self.close()


# ========================================
# CONVENIENCE CLASSES FOR SPECIFIC STREAMS
# ========================================

class KlineStream(AsterWebSocket):
    """WebSocket stream for candlestick/kline data."""

    def __init__(self, symbol: str, interval: str):
        """
        Initialize kline stream.

        Args:
            symbol: Trading pair (e.g., "btcusdt")
            interval: Timeframe (1m, 5m, 15m, 1h, 4h, 1d)
        """
        super().__init__()
        self.symbol = symbol.lower()
        self.interval = interval
        self.stream_name = f"{self.symbol}@kline_{interval}"

    async def start(self, on_kline: Callable):
        """
        Start kline stream.

        Args:
            on_kline: Async callback function that receives kline data
                     Signature: async def callback(kline_data: dict)
        """
        self.on('kline', on_kline)
        await self.connect([self.stream_name])


class TickerStream(AsterWebSocket):
    """WebSocket stream for 24hr ticker statistics."""

    def __init__(self, symbol: Optional[str] = None):
        """
        Initialize ticker stream.

        Args:
            symbol: Trading pair (e.g., "btcusdt"), or None for all tickers
        """
        super().__init__()
        if symbol:
            self.stream_name = f"{symbol.lower()}@ticker"
        else:
            self.stream_name = "!ticker@arr"

    async def start(self, on_ticker: Callable):
        """
        Start ticker stream.

        Args:
            on_ticker: Async callback for ticker updates
        """
        self.on('24hrTicker', on_ticker)
        await self.connect([self.stream_name])


class MarkPriceStream(AsterWebSocket):
    """WebSocket stream for mark price and funding rate."""

    def __init__(self, symbol: Optional[str] = None, update_speed: int = 3000):
        """
        Initialize mark price stream.

        Args:
            symbol: Trading pair (e.g., "btcusdt"), or None for all symbols
            update_speed: Update interval in ms (1000 or 3000)
        """
        super().__init__()
        if symbol:
            self.stream_name = f"{symbol.lower()}@markPrice@{update_speed}ms"
        else:
            self.stream_name = f"!markPrice@arr@{update_speed}ms"

    async def start(self, on_mark_price: Callable):
        """
        Start mark price stream.

        Args:
            on_mark_price: Async callback for mark price updates
        """
        self.on('markPriceUpdate', on_mark_price)
        await self.connect([self.stream_name])


class MultiStream(AsterWebSocket):
    """WebSocket stream for multiple subscriptions."""

    def __init__(self, streams: List[str]):
        """
        Initialize multi-stream connection.

        Args:
            streams: List of stream names
                    e.g., ["btcusdt@kline_5m", "ethusdt@ticker", "!markPrice@arr"]
        """
        super().__init__()
        self.stream_names = streams

    async def start(self):
        """Start multi-stream connection."""
        await self.connect(self.stream_names)
