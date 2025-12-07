"""
Aster DEX Adapter

Wraps the existing AsterClient to conform to ExchangeAdapter interface.
"""

from typing import List, Dict, Any, Optional

from src.data.exchange_adapter import ExchangeAdapter
from src.data.aster_client import AsterClient


class AsterAdapter(ExchangeAdapter):
    """
    Adapter for Aster DEX using existing AsterClient.

    Wraps AsterClient to provide the unified ExchangeAdapter interface.
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        api_secret: Optional[str] = None
    ):
        """
        Initialize Aster adapter.

        Args:
            api_key: API key (defaults to settings.ASTER_API_KEY)
            api_secret: API secret (defaults to settings.ASTER_API_SECRET)
        """
        self.client = AsterClient(api_key, api_secret)
        self._session_active = False

    # ========================================================================
    # LIFECYCLE
    # ========================================================================

    async def connect(self):
        """Connect to Aster (initialize session)."""
        await self.client.__aenter__()
        self._session_active = True

    async def disconnect(self):
        """Disconnect from Aster (close session)."""
        await self.client.__aexit__(None, None, None)
        self._session_active = False

    # ========================================================================
    # MARKET DATA
    # ========================================================================

    async def get_klines(
        self, symbol: str, interval: str, limit: int
    ) -> List[List]:
        """Get OHLCV candlestick data."""
        return await self.client.get_klines(symbol, interval, limit)

    async def get_current_price(self, symbol: str) -> float:
        """Get current market price."""
        return await self.client.get_current_price(symbol)

    async def get_funding_rate(
        self, symbol: str, limit: int = 1
    ) -> List[Dict]:
        """Get funding rate history."""
        return await self.client.get_funding_rate(symbol=symbol, limit=limit)

    # ========================================================================
    # TRADING
    # ========================================================================

    async def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: float,
        price: Optional[float] = None,
        **kwargs
    ) -> Dict:
        """Place an order."""
        return await self.client.place_order(
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
            **kwargs
        )

    async def cancel_order(self, symbol: str, order_id: int) -> Dict:
        """Cancel an order."""
        return await self.client.cancel_order(symbol=symbol, order_id=order_id)

    async def cancel_all_orders(self, symbol: str) -> Dict:
        """Cancel all open orders for a symbol."""
        return await self.client.cancel_all_orders(symbol)

    async def get_open_orders(
        self, symbol: Optional[str] = None
    ) -> List[Dict]:
        """Get all open orders."""
        return await self.client.get_open_orders(symbol)

    async def get_account_balance(self) -> List[Dict]:
        """Get account balance."""
        return await self.client.get_account_balance()

    async def get_position_info(
        self, symbol: Optional[str] = None
    ) -> List[Dict]:
        """Get position information."""
        return await self.client.get_position_info(symbol)

    async def change_leverage(self, symbol: str, leverage: int) -> Dict:
        """Change leverage for a symbol."""
        return await self.client.change_leverage(symbol, leverage)
