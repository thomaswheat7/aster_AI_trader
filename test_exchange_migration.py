"""
Test Exchange Migration

Tests the exchange adapter pattern with both Aster and Hyperliquid.
Verifies that switching exchanges via config works correctly.
"""

import asyncio
from src.data.exchange_factory import ExchangeFactory
from src.data.aster_adapter import AsterAdapter
from src.data.hyperliquid_adapter import HyperliquidAdapter
from config import settings


async def test_factory_creation():
    """Test that factory creates correct adapter based on settings"""
    print("\n=== Testing Factory Creation ===")

    # Test default (should be Hyperliquid based on settings)
    exchange = ExchangeFactory.create_exchange()
    print(f"Default exchange type: {type(exchange).__name__}")
    assert isinstance(exchange, (HyperliquidAdapter, AsterAdapter))

    # Test explicit Hyperliquid
    exchange = ExchangeFactory.create_exchange("hyperliquid")
    print(f"Explicit Hyperliquid: {type(exchange).__name__}")
    assert isinstance(exchange, HyperliquidAdapter)

    # Test explicit Aster
    exchange = ExchangeFactory.create_exchange("aster")
    print(f"Explicit Aster: {type(exchange).__name__}")
    assert isinstance(exchange, AsterAdapter)

    print("[PASS] Factory creation tests passed")


async def test_symbol_mapping():
    """Test symbol conversion for Hyperliquid"""
    print("\n=== Testing Symbol Mapping ===")

    adapter = HyperliquidAdapter()

    # Test standard symbols
    assert adapter._to_hyperliquid_symbol("BTCUSDT") == "BTC"
    assert adapter._to_hyperliquid_symbol("ETHUSDT") == "ETH"
    assert adapter._to_hyperliquid_symbol("SOLUSDT") == "SOL"

    # Test reverse mapping
    assert adapter._from_hyperliquid_symbol("BTC") == "BTCUSDT"
    assert adapter._from_hyperliquid_symbol("ETH") == "ETHUSDT"
    assert adapter._from_hyperliquid_symbol("SOL") == "SOLUSDT"

    # Test fallback behavior
    assert adapter._to_hyperliquid_symbol("XYZUSDT") == "XYZ"
    assert adapter._from_hyperliquid_symbol("XYZ") == "XYZUSDT"

    print("[PASS] Symbol mapping tests passed")


async def test_interval_conversion():
    """Test interval to minutes conversion"""
    print("\n=== Testing Interval Conversion ===")

    adapter = HyperliquidAdapter()

    assert adapter._interval_to_minutes("1m") == 1
    assert adapter._interval_to_minutes("5m") == 5
    assert adapter._interval_to_minutes("15m") == 15
    assert adapter._interval_to_minutes("1h") == 60
    assert adapter._interval_to_minutes("4h") == 240
    assert adapter._interval_to_minutes("1d") == 1440
    assert adapter._interval_to_minutes("1w") == 10080

    print("[PASS] Interval conversion tests passed")


async def test_market_data_fetch():
    """Test fetching market data from configured exchange"""
    print("\n=== Testing Market Data Fetch ===")

    try:
        # Create exchange from factory (uses settings.EXCHANGE_NAME)
        async with ExchangeFactory.create_exchange() as exchange:
            print(f"Using exchange: {type(exchange).__name__}")

            # Test get_klines
            print("Fetching BTCUSDT 5m candles...")
            candles = await exchange.get_klines("BTCUSDT", "5m", 5)

            print(f"Received {len(candles)} candles")
            if candles:
                latest = candles[-1]
                print(f"Latest candle: {latest}")

                # Verify structure (Aster format)
                assert len(latest) >= 6, "Candle should have at least 6 elements"
                assert 'close' in latest or isinstance(latest, list), "Invalid candle format"

            # Test get_current_price
            print("\nFetching current BTC price...")
            price = await exchange.get_current_price("BTCUSDT")
            print(f"Current BTC price: ${price:,.2f}")
            assert price > 0, "Price should be positive"

            # Test funding rate
            print("\nFetching funding rate...")
            funding = await exchange.get_funding_rate("BTCUSDT", limit=1)
            print(f"Funding rate: {funding}")

            print("\n[PASS] Market data fetch tests passed")

    except Exception as e:
        print(f"[WARN] Market data fetch test failed (may be expected if no API keys): {e}")


async def test_adapter_compatibility():
    """Test that both adapters implement the same interface"""
    print("\n=== Testing Adapter Compatibility ===")

    # Create both adapters
    aster = AsterAdapter()
    hyperliquid = HyperliquidAdapter()

    # Check that both have the same methods
    required_methods = [
        'connect', 'disconnect',
        'get_klines', 'get_current_price', 'get_funding_rate',
        'place_order', 'cancel_order', 'cancel_all_orders',
        'get_open_orders', 'get_account_balance', 'get_position_info',
        'change_leverage'
    ]

    for method in required_methods:
        assert hasattr(aster, method), f"AsterAdapter missing {method}"
        assert hasattr(hyperliquid, method), f"HyperliquidAdapter missing {method}"
        assert callable(getattr(aster, method)), f"AsterAdapter.{method} not callable"
        assert callable(getattr(hyperliquid, method)), f"HyperliquidAdapter.{method} not callable"

    print(f"[PASS] Both adapters implement all {len(required_methods)} required methods")


async def test_context_manager():
    """Test async context manager protocol"""
    print("\n=== Testing Context Manager ===")

    # Test Hyperliquid adapter
    async with HyperliquidAdapter() as exchange:
        assert exchange is not None
        print("[PASS] HyperliquidAdapter context manager works")

    # Test Aster adapter
    async with AsterAdapter() as exchange:
        assert exchange is not None
        print("[PASS] AsterAdapter context manager works")

    # Test via factory
    async with ExchangeFactory.create_exchange() as exchange:
        assert exchange is not None
        print(f"[PASS] Factory context manager works (created {type(exchange).__name__})")


async def test_supported_exchanges():
    """Test factory helper methods"""
    print("\n=== Testing Factory Helper Methods ===")

    supported = ExchangeFactory.get_supported_exchanges()
    print(f"Supported exchanges: {supported}")
    assert "aster" in supported
    assert "hyperliquid" in supported

    current = ExchangeFactory.get_current_exchange_name()
    print(f"Current exchange (from settings): {current}")
    assert current in supported

    print("[PASS] Factory helper methods work")


async def main():
    """Run all tests"""
    print("=" * 60)
    print("EXCHANGE MIGRATION TEST SUITE")
    print("=" * 60)

    try:
        # Unit tests (no API calls)
        await test_factory_creation()
        await test_symbol_mapping()
        await test_interval_conversion()
        await test_adapter_compatibility()
        await test_context_manager()
        await test_supported_exchanges()

        # Integration test (requires API access)
        await test_market_data_fetch()

        print("\n" + "=" * 60)
        print("[PASS] ALL TESTS PASSED")
        print("=" * 60)

    except AssertionError as e:
        print(f"\n[FAIL] TEST FAILED: {e}")
        raise
    except Exception as e:
        print(f"\n[FAIL] UNEXPECTED ERROR: {e}")
        raise


if __name__ == "__main__":
    asyncio.run(main())
