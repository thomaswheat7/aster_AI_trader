"""
Hyperliquid DEX Adapter

Adapts Hyperliquid Python SDK to conform to ExchangeAdapter interface.
"""

import asyncio
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta

from hyperliquid.info import Info
from hyperliquid.exchange import Exchange
from eth_account import Account

from src.data.exchange_adapter import ExchangeAdapter


class HyperliquidAdapter(ExchangeAdapter):
    """
    Adapter for Hyperliquid DEX.

    Wraps Hyperliquid Python SDK to provide the unified ExchangeAdapter interface.
    Normalizes data formats and symbol naming to match Aster format.
    """

    # Symbol mappings: Standard format (BTCUSDT) -> Hyperliquid format (BTC)
    SYMBOL_MAP = {
        "BTCUSDT": "BTC",
        "ETHUSDT": "ETH",
        "SOLUSDT": "SOL",
        "BNBUSDT": "BNB",
        "ADAUSDT": "ADA",
        "DOGEUSDT": "DOGE",
        "XRPUSDT": "XRP",
        "DOTUSDT": "DOT",
        "MATICUSDT": "MATIC",
        "AVAXUSDT": "AVAX",
    }

    # Reverse map: Hyperliquid (BTC) -> Standard (BTCUSDT)
    REVERSE_SYMBOL_MAP = {v: k for k, v in SYMBOL_MAP.items()}

    # Interval mappings (both use same format, but include for consistency)
    INTERVAL_MAP = {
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

    def __init__(
        self,
        private_key: Optional[str] = None,
        testnet: bool = True
    ):
        """
        Initialize Hyperliquid adapter.

        Args:
            private_key: Ethereum private key (hex string)
                        If None, creates read-only instance (market data only)
            testnet: Use testnet (True) or mainnet (False)
        """
        base_url = "https://api.hyperliquid-testnet.xyz" if testnet else None

        if private_key:
            # Trading mode - need account
            account = Account.from_key(private_key)
            self.exchange = Exchange(account, base_url=base_url)
            self.info = self.exchange.info
            self.address = account.address
        else:
            # Read-only mode (market data only)
            self.info = Info(base_url=base_url, skip_ws=True)
            self.exchange = None
            self.address = None

        self.testnet = testnet

    # ========================================================================
    # SYMBOL CONVERSION
    # ========================================================================

    def _to_hyperliquid_symbol(self, symbol: str) -> str:
        """
        Convert standard symbol to Hyperliquid format.

        BTCUSDT -> BTC
        """
        # Try direct mapping first
        if symbol in self.SYMBOL_MAP:
            return self.SYMBOL_MAP[symbol]

        # Fallback: remove USDT suffix
        if symbol.endswith("USDT"):
            return symbol[:-4]

        # Already in correct format
        return symbol

    def _from_hyperliquid_symbol(self, coin: str) -> str:
        """
        Convert Hyperliquid symbol to standard format.

        BTC -> BTCUSDT
        """
        # Try reverse mapping first
        if coin in self.REVERSE_SYMBOL_MAP:
            return self.REVERSE_SYMBOL_MAP[coin]

        # Fallback: add USDT suffix
        return f"{coin}USDT"

    @staticmethod
    def _interval_to_minutes(interval: str) -> int:
        """
        Convert interval string to minutes.

        1h -> 60
        4h -> 240
        1d -> 1440
        """
        multipliers = {"m": 1, "h": 60, "d": 1440, "w": 10080, "M": 43200}
        unit = interval[-1]
        value = int(interval[:-1])
        return value * multipliers.get(unit, 1)

    # ========================================================================
    # LIFECYCLE
    # ========================================================================

    async def connect(self):
        """Connect to Hyperliquid (no-op, connection is automatic)."""
        # Hyperliquid SDK doesn't require explicit connection
        pass

    async def disconnect(self):
        """Disconnect from Hyperliquid (close websocket if active)."""
        if self.info.ws_manager:
            self.info.disconnect_websocket()

    # ========================================================================
    # MARKET DATA
    # ========================================================================

    async def get_klines(
        self, symbol: str, interval: str, limit: int
    ) -> List[List]:
        """
        Get OHLCV candlestick data.

        Converts Hyperliquid candle format to Aster format.
        """
        coin = self._to_hyperliquid_symbol(symbol)
        hl_interval = self.INTERVAL_MAP.get(interval, interval)

        # Calculate time range from limit
        now = datetime.utcnow()
        interval_minutes = self._interval_to_minutes(interval)
        start_time = int(
            (now - timedelta(minutes=interval_minutes * limit)).timestamp() * 1000
        )
        end_time = int(now.timestamp() * 1000)

        # Get candles from Hyperliquid (sync call, wrap in executor)
        loop = asyncio.get_event_loop()
        candles = await loop.run_in_executor(
            None,
            self.info.candles_snapshot,
            coin,
            hl_interval,
            start_time,
            end_time
        )

        # Convert to Aster format: [timestamp, open, high, low, close, volume, ...]
        result = []
        for candle in candles[-limit:]:  # Take last 'limit' candles
            result.append([
                candle['t'],              # timestamp (open time)
                candle['o'],              # open
                candle['h'],              # high
                candle['l'],              # low
                candle['c'],              # close
                candle['v'],              # volume
                candle['T'],              # close time
                '0',                      # quote volume (not provided by HL)
                candle['n'],              # number of trades
                '0',                      # taker buy base volume (not provided)
                '0'                       # taker buy quote volume (not provided)
            ])

        return result

    async def get_current_price(self, symbol: str) -> float:
        """Get current market price (midpoint)."""
        coin = self._to_hyperliquid_symbol(symbol)

        # Get all mids (sync call, wrap in executor)
        loop = asyncio.get_event_loop()
        mids = await loop.run_in_executor(None, self.info.all_mids)

        return float(mids[coin])

    async def get_funding_rate(
        self, symbol: str, limit: int = 1
    ) -> List[Dict]:
        """
        Get funding rate.

        Note: Hyperliquid doesn't provide historical funding rates easily.
        Returns current/estimated funding rate.
        """
        # For now, return a simple estimate
        # In production, you'd want to fetch actual funding rate from meta
        return [{
            "fundingRate": "0.0001",  # Default estimate
            "timestamp": int(datetime.utcnow().timestamp() * 1000)
        }]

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
        """
        Place an order.

        Converts Aster-style order to Hyperliquid format.
        """
        if not self.exchange:
            raise ValueError("Trading not available - no private key provided")

        coin = self._to_hyperliquid_symbol(symbol)
        is_buy = side.upper() == "BUY"

        # Convert order type
        loop = asyncio.get_event_loop()

        if order_type.upper() == "MARKET":
            # Market order
            slippage = kwargs.get('slippage', 0.01)  # 1% default slippage
            result = await loop.run_in_executor(
                None,
                self.exchange.market_open,
                coin,
                is_buy,
                quantity,
                None,
                slippage
            )
        elif order_type.upper() == "LIMIT":
            if not price:
                raise ValueError("LIMIT orders require price")

            # Limit order
            reduce_only = kwargs.get('reduce_only', False)
            cloid = kwargs.get('cloid', None)

            result = await loop.run_in_executor(
                None,
                self.exchange.order,
                coin,
                is_buy,
                quantity,
                price,
                {"limit": {"tif": "Gtc"}},
                reduce_only,
                cloid
            )
        else:
            raise ValueError(f"Unsupported order type: {order_type}")

        return result

    async def cancel_order(self, symbol: str, order_id: int) -> Dict:
        """Cancel an order by order ID."""
        if not self.exchange:
            raise ValueError("Trading not available - no private key provided")

        coin = self._to_hyperliquid_symbol(symbol)

        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(
            None,
            self.exchange.cancel,
            coin,
            order_id
        )

        return result

    async def cancel_all_orders(self, symbol: str) -> Dict:
        """
        Cancel all open orders for a symbol.

        Note: Hyperliquid doesn't have a native cancel_all method,
        so we get open orders and cancel them individually.
        """
        if not self.exchange:
            raise ValueError("Trading not available - no private key provided")

        # Get open orders for this symbol
        open_orders = await self.get_open_orders(symbol)

        # Cancel each order
        results = []
        for order in open_orders:
            try:
                result = await self.cancel_order(symbol, order['oid'])
                results.append(result)
            except Exception as e:
                results.append({"error": str(e), "oid": order['oid']})

        return {"status": "ok", "cancelled": len(results), "results": results}

    async def get_open_orders(
        self, symbol: Optional[str] = None
    ) -> List[Dict]:
        """Get all open orders (optionally filtered by symbol)."""
        if not self.address:
            return []

        loop = asyncio.get_event_loop()
        orders = await loop.run_in_executor(
            None,
            self.info.open_orders,
            self.address
        )

        # Filter by symbol if provided
        if symbol:
            coin = self._to_hyperliquid_symbol(symbol)
            orders = [o for o in orders if o['coin'] == coin]

        return orders

    async def get_account_balance(self) -> List[Dict]:
        """Get account balance."""
        if not self.address:
            return []

        loop = asyncio.get_event_loop()
        user_state = await loop.run_in_executor(
            None,
            self.info.user_state,
            self.address
        )

        # Convert to Aster-like format
        margin_summary = user_state.get("marginSummary", {})

        return [{
            "asset": "USDT",
            "balance": margin_summary.get("accountValue", "0"),
            "availableBalance": str(
                float(margin_summary.get("accountValue", "0")) -
                float(margin_summary.get("totalMarginUsed", "0"))
            )
        }]

    async def get_position_info(
        self, symbol: Optional[str] = None
    ) -> List[Dict]:
        """Get position information."""
        if not self.address:
            return []

        loop = asyncio.get_event_loop()
        user_state = await loop.run_in_executor(
            None,
            self.info.user_state,
            self.address
        )

        positions = []

        for asset_pos in user_state.get("assetPositions", []):
            position = asset_pos["position"]
            coin = position["coin"]

            # Skip if no position
            if float(position.get("szi", "0")) == 0:
                continue

            # Filter by symbol if provided
            if symbol:
                target_coin = self._to_hyperliquid_symbol(symbol)
                if coin != target_coin:
                    continue

            # Convert to Aster-like format
            positions.append({
                "symbol": self._from_hyperliquid_symbol(coin),
                "positionAmt": position.get("szi", "0"),
                "entryPrice": position.get("entryPx", "0"),
                "unrealizedProfit": position.get("unrealizedPnl", "0"),
                "leverage": position.get("leverage", {}).get("value", "1"),
                "marginType": position.get("leverage", {}).get("type", "cross").upper()
            })

        return positions

    async def change_leverage(self, symbol: str, leverage: int) -> Dict:
        """
        Change leverage for a symbol.

        Note: Hyperliquid uses update_leverage method.
        """
        if not self.exchange:
            raise ValueError("Trading not available - no private key provided")

        coin = self._to_hyperliquid_symbol(symbol)

        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(
            None,
            self.exchange.update_leverage,
            leverage,
            coin
        )

        return result
