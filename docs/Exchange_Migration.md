# Exchange Migration Guide

## Overview

The crypto bot now supports **dual exchange integration** with the ability to switch between exchanges via simple configuration changes. This enables you to:

- Switch from Aster DEX to Hyperliquid DEX (or vice versa) without code changes
- Test different exchanges for optimal execution and spreads
- Migrate seamlessly as exchange conditions change

## Architecture

### Adapter Pattern

The system uses the **Adapter Pattern** to provide a unified interface across different exchanges:

```
┌──────────────────────────────────────────────────────────────┐
│                    AI Components                             │
│  (haiku_scout.py, sonnet_tactician.py, opus_strategist.py)  │
└───────────────────────┬──────────────────────────────────────┘
                        │
                        ▼
┌──────────────────────────────────────────────────────────────┐
│                  ExchangeFactory                             │
│  (Reads settings.EXCHANGE_NAME and creates adapter)         │
└───────────┬──────────────────────────────────────────────────┘
            │
            ├─────────────┬─────────────────┐
            │             │                 │
            ▼             ▼                 ▼
┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐
│ ExchangeAdapter │  │ AsterAdapter    │  │ HyperliquidAdapter│
│   (Interface)   │  │   (Wrapper)     │  │   (Hyperliquid  │
│                 │  │                 │  │     SDK)        │
└─────────────────┘  └────────┬────────┘  └────────┬────────┘
                              │                    │
                              ▼                    ▼
                     ┌─────────────────┐  ┌─────────────────┐
                     │  AsterClient    │  │ Hyperliquid SDK │
                     │  (Aster API)    │  │ (Info/Exchange) │
                     └─────────────────┘  └─────────────────┘
```

### Key Components

#### 1. ExchangeAdapter (Interface)
**File**: `src/data/exchange_adapter.py`

Abstract base class defining the unified interface:
- Market data: `get_klines()`, `get_current_price()`, `get_funding_rate()`
- Trading: `place_order()`, `cancel_order()`, `get_position_info()`
- Lifecycle: `connect()`, `disconnect()`

#### 2. AsterAdapter (Wrapper)
**File**: `src/data/aster_adapter.py`

Wraps the existing AsterClient to conform to the ExchangeAdapter interface. Simple delegation pattern - no data transformation needed as Aster was the original format.

#### 3. HyperliquidAdapter (SDK Integration)
**File**: `src/data/hyperliquid_adapter.py`

Integrates Hyperliquid Python SDK with the following features:
- **Symbol mapping**: Converts `BTCUSDT` ↔ `BTC`
- **Data format normalization**: Transforms Hyperliquid candle format to Aster format
- **Async wrapping**: Uses `asyncio.run_in_executor()` to wrap synchronous SDK calls
- **Authentication**: Uses Ethereum private key instead of API key/secret
- **Read-only mode**: Can fetch market data without private key (trading disabled)

#### 4. ExchangeFactory (Creator)
**File**: `src/data/exchange_factory.py`

Factory pattern for creating the appropriate adapter:
```python
# Creates adapter based on settings.EXCHANGE_NAME
exchange = ExchangeFactory.create_exchange()

# Or explicitly specify exchange
exchange = ExchangeFactory.create_exchange("hyperliquid")
exchange = ExchangeFactory.create_exchange("aster")
```

## Configuration

### Settings File
**File**: `config/settings.py`

```python
# Exchange Selection
EXCHANGE_NAME: str = "hyperliquid"  # "aster" or "hyperliquid"

# Aster DEX Configuration (kept for backward compatibility)
ASTER_API_KEY: str = ""
ASTER_API_SECRET: str = ""
ASTER_BASE_URL: str = "https://fapi.asterdex.com"
ASTER_WS_URL: str = "wss://fstream.asterdex.com"

# Hyperliquid Configuration
HYPERLIQUID_PRIVATE_KEY: str = ""  # Ethereum private key (0x...)
HYPERLIQUID_TESTNET: bool = True   # Use testnet by default
HYPERLIQUID_BASE_URL: str = ""     # Optional custom URL
```

### How to Switch Exchanges

**To use Hyperliquid** (default):
1. Set `EXCHANGE_NAME = "hyperliquid"` in settings
2. (Optional) Set `HYPERLIQUID_PRIVATE_KEY` for trading (read-only mode works without key)
3. Set `HYPERLIQUID_TESTNET = True` for testnet or `False` for mainnet
4. Restart the bot

**To use Aster**:
1. Set `EXCHANGE_NAME = "aster"` in settings
2. Ensure `ASTER_API_KEY` and `ASTER_API_SECRET` are set
3. Restart the bot

## Symbol Mapping

### Standard Format (Unified)
Used throughout the codebase: `BTCUSDT`, `ETHUSDT`, `SOLUSDT`, etc.

### Exchange-Specific Formats

| Standard | Aster | Hyperliquid |
|----------|-------|-------------|
| BTCUSDT  | BTCUSDT | BTC |
| ETHUSDT  | ETHUSDT | ETH |
| SOLUSDT  | SOLUSDT | SOL |
| BNBUSDT  | BNBUSDT | BNB |
| ADAUSDT  | ADAUSDT | ADA |

The adapters handle all symbol conversion automatically. You always use the **standard format** in your code.

## Data Format Normalization

Both adapters return data in the **Aster format** (standardized format):

### Klines (OHLCV)
```python
[
    timestamp,        # Open time (ms)
    open,            # Open price
    high,            # High price
    low,             # Low price
    close,           # Close price
    volume,          # Volume
    close_time,      # Close time (ms)
    quote_volume,    # Quote asset volume
    trades,          # Number of trades
    taker_buy_base,  # Taker buy base asset volume
    taker_buy_quote  # Taker buy quote asset volume
]
```

### Funding Rate
```python
{
    "fundingRate": "0.0001",
    "timestamp": 1234567890000
}
```

## Usage Examples

### Basic Market Data Fetch
```python
from src.data.exchange_factory import ExchangeFactory

# Create exchange (reads from settings.EXCHANGE_NAME)
async with ExchangeFactory.create_exchange() as exchange:
    # Get candles - works with both exchanges
    candles = await exchange.get_klines("BTCUSDT", "5m", 20)

    # Get current price
    price = await exchange.get_current_price("BTCUSDT")

    # Get funding rate
    funding = await exchange.get_funding_rate("BTCUSDT", limit=1)
```

### Explicit Exchange Selection
```python
# Force specific exchange regardless of settings
async with ExchangeFactory.create_exchange("hyperliquid") as exchange:
    candles = await exchange.get_klines("BTCUSDT", "1h", 24)
```

### Trading Operations
```python
async with ExchangeFactory.create_exchange() as exchange:
    # Place market order
    result = await exchange.place_order(
        symbol="BTCUSDT",
        side="BUY",
        order_type="MARKET",
        quantity=0.01
    )

    # Place limit order
    result = await exchange.place_order(
        symbol="BTCUSDT",
        side="BUY",
        order_type="LIMIT",
        quantity=0.01,
        price=50000
    )

    # Get positions
    positions = await exchange.get_position_info()

    # Get account balance
    balance = await exchange.get_account_balance()
```

## Authentication

### Aster DEX
- Uses **API Key + Secret** authentication
- Set in `ASTER_API_KEY` and `ASTER_API_SECRET`
- Requires account registration on Aster

### Hyperliquid
- Uses **Ethereum wallet** authentication
- Set Ethereum private key in `HYPERLIQUID_PRIVATE_KEY` (format: `0x...`)
- **Read-only mode**: Leave private key empty to fetch market data without trading
- Testnet vs Mainnet controlled by `HYPERLIQUID_TESTNET` setting

## Testing

### Offline Tests
```bash
python test_exchange_offline.py
```

Tests:
- Factory creation with different exchanges
- Symbol mapping (Hyperliquid)
- Interval conversion
- Interface compatibility
- Helper methods

### Live Market Data Test
```bash
python test_exchange_migration.py
```

Tests actual market data fetching (requires network access).

**Note**: Hyperliquid works in read-only mode without API keys. Aster requires valid API credentials.

## Migration Checklist

When migrating from Aster to Hyperliquid:

- [x] Install Hyperliquid SDK: `pip install hyperliquid-python-sdk`
- [x] Create exchange adapter interface
- [x] Create Aster adapter wrapper
- [x] Create Hyperliquid adapter
- [x] Create exchange factory
- [x] Update settings with exchange selection
- [x] Update AI components to use factory
- [x] Create adapter tests
- [x] Update documentation

## Technical Details

### Why Hyperliquid?
- **Faster executions**: Lower latency than Aster
- **Tighter spreads**: Better for scalping and intraday trading
- **Transparent order book**: Fully on-chain, verifiable data
- **Well-maintained SDK**: Official Python SDK with good documentation

### Why Keep Aster Support?
- **Backward compatibility**: Existing code continues to work
- **Flexibility**: Switch back if Hyperliquid has issues
- **Testing**: Compare execution quality between exchanges
- **Risk management**: Don't lock into single exchange

### Async Wrapping
Hyperliquid SDK is synchronous, but our codebase is async. Solution:
```python
loop = asyncio.get_event_loop()
result = await loop.run_in_executor(
    None,
    self.info.candles_snapshot,
    coin, interval, start_time, end_time
)
```

This wraps synchronous calls without blocking the event loop.

## Troubleshooting

### "Unknown exchange" Error
- Check `settings.EXCHANGE_NAME` is either "aster" or "hyperliquid"
- Case-insensitive, but use lowercase

### Symbol Not Found
- Ensure you're using standard format (BTCUSDT, not BTC)
- Adapters handle conversion internally

### No Market Data with Hyperliquid
- Check internet connection (Hyperliquid uses public API)
- Verify testnet/mainnet setting matches your intent
- No API key needed for market data

### Trading Disabled with Hyperliquid
- Set `HYPERLIQUID_PRIVATE_KEY` in settings
- Ensure private key format is correct (0x...)
- Check you're on correct network (testnet vs mainnet)

### Slow Performance
- Hyperliquid SDK calls are synchronous (wrapped in executor)
- For bulk operations, consider batching requests
- Check network latency to Hyperliquid endpoints

## Future Enhancements

Potential improvements:
- Add more exchanges (Binance, OKX, etc.)
- Implement connection pooling for better performance
- Add exchange-specific optimizations
- Implement smart order routing across multiple exchanges
- Add exchange health monitoring and automatic failover

## Files Modified/Created

### Created
- `src/data/exchange_adapter.py` - Interface definition
- `src/data/aster_adapter.py` - Aster wrapper
- `src/data/hyperliquid_adapter.py` - Hyperliquid integration
- `src/data/exchange_factory.py` - Factory pattern
- `test_exchange_offline.py` - Offline tests
- `test_exchange_migration.py` - Integration tests
- `docs/Exchange_Migration.md` - This document

### Modified
- `config/settings.py` - Added exchange configuration
- `src/data/__init__.py` - Export new components
- `src/ai/haiku_scout.py` - Use ExchangeFactory
- `src/ai/sonnet_tactician.py` - Use ExchangeFactory
- `src/ai/opus_strategist.py` - Use ExchangeFactory

## Conclusion

The exchange migration is complete and operational. You can now:

1. **Switch exchanges** by changing one setting
2. **Test both exchanges** to find optimal execution
3. **Seamlessly migrate** as market conditions change
4. **Maintain backward compatibility** with existing Aster code

The adapter pattern ensures that future exchange integrations follow the same clean architecture.
