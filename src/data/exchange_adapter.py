"""
Exchange Adapter Interface

Provides a unified interface for market data and trading operations
across different exchanges (Aster, Hyperliquid, etc.).
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional


class ExchangeAdapter(ABC):
    """
    Abstract base class for exchange adapters.

    Provides a unified interface for market data and trading operations
    across different exchanges (Aster, Hyperliquid, etc.).
    """

    # ========================================================================
    # MARKET DATA METHODS
    # ========================================================================

    @abstractmethod
    async def get_klines(
        self, symbol: str, interval: str, limit: int
    ) -> List[List]:
        """
        Get OHLCV candlestick data.

        Args:
            symbol: Trading pair (e.g., "BTCUSDT")
            interval: Timeframe (e.g., "5m", "1h", "1d")
            limit: Number of candles to retrieve

        Returns:
            List of candles in format:
            [timestamp, open, high, low, close, volume, close_time, ...]
        """
        pass

    @abstractmethod
    async def get_current_price(self, symbol: str) -> float:
        """
        Get current market price.

        Args:
            symbol: Trading pair (e.g., "BTCUSDT")

        Returns:
            Current price as float
        """
        pass

    @abstractmethod
    async def get_funding_rate(
        self, symbol: str, limit: int = 1
    ) -> List[Dict]:
        """
        Get funding rate history.

        Args:
            symbol: Trading pair (e.g., "BTCUSDT")
            limit: Number of funding rate entries to retrieve

        Returns:
            List of funding rate data
        """
        pass

    # ========================================================================
    # TRADING METHODS
    # ========================================================================

    @abstractmethod
    async def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: float,
        price: Optional[float] = None,
        **kwargs
    ) -> Dict:
        """
        Place an order.

        Args:
            symbol: Trading pair (e.g., "BTCUSDT")
            side: "BUY" or "SELL"
            order_type: "MARKET", "LIMIT", etc.
            quantity: Order quantity
            price: Order price (required for LIMIT orders)
            **kwargs: Additional order parameters

        Returns:
            Order response dictionary
        """
        pass

    @abstractmethod
    async def cancel_order(self, symbol: str, order_id: int) -> Dict:
        """
        Cancel an order.

        Args:
            symbol: Trading pair (e.g., "BTCUSDT")
            order_id: Order ID to cancel

        Returns:
            Cancellation response dictionary
        """
        pass

    @abstractmethod
    async def cancel_all_orders(self, symbol: str) -> Dict:
        """
        Cancel all open orders for a symbol.

        Args:
            symbol: Trading pair (e.g., "BTCUSDT")

        Returns:
            Cancellation response dictionary
        """
        pass

    @abstractmethod
    async def get_open_orders(
        self, symbol: Optional[str] = None
    ) -> List[Dict]:
        """
        Get all open orders.

        Args:
            symbol: Trading pair (optional, returns all if None)

        Returns:
            List of open orders
        """
        pass

    @abstractmethod
    async def get_account_balance(self) -> List[Dict]:
        """
        Get account balance.

        Returns:
            List of account balances by asset
        """
        pass

    @abstractmethod
    async def get_position_info(
        self, symbol: Optional[str] = None
    ) -> List[Dict]:
        """
        Get position information.

        Args:
            symbol: Trading pair (optional, returns all if None)

        Returns:
            List of position information
        """
        pass

    @abstractmethod
    async def change_leverage(self, symbol: str, leverage: int) -> Dict:
        """
        Change leverage for a symbol.

        Args:
            symbol: Trading pair (e.g., "BTCUSDT")
            leverage: Leverage level

        Returns:
            Leverage change response
        """
        pass

    # ========================================================================
    # LIFECYCLE METHODS
    # ========================================================================

    @abstractmethod
    async def connect(self):
        """Connect to exchange (if needed)."""
        pass

    @abstractmethod
    async def disconnect(self):
        """Disconnect from exchange (if needed)."""
        pass

    # ========================================================================
    # CONTEXT MANAGER SUPPORT
    # ========================================================================

    async def __aenter__(self):
        """Async context manager entry."""
        await self.connect()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.disconnect()
