"""
Offline Exchange Migration Tests

Tests the exchange adapter pattern without requiring network access.
"""

from src.data.exchange_factory import ExchangeFactory
from src.data.aster_adapter import AsterAdapter
from src.data.hyperliquid_adapter import HyperliquidAdapter


def test_factory_creation():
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


def test_symbol_mapping():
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


def test_interval_conversion():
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


def test_adapter_compatibility():
    """Test that both adapters implement the same interface"""
    print("\n=== Testing Adapter Compatibility ===")

    # Create both adapters (without connecting)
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


def test_supported_exchanges():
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


def main():
    """Run all offline tests"""
    print("=" * 60)
    print("EXCHANGE MIGRATION TEST SUITE (OFFLINE)")
    print("=" * 60)

    try:
        test_factory_creation()
        test_symbol_mapping()
        test_interval_conversion()
        test_adapter_compatibility()
        test_supported_exchanges()

        print("\n" + "=" * 60)
        print("[PASS] ALL OFFLINE TESTS PASSED")
        print("=" * 60)
        print("\nNOTE: To test market data fetching, ensure you have:")
        print("  - Hyperliquid: No API key needed (read-only mode)")
        print("  - Aster: ASTER_API_KEY and ASTER_API_SECRET in settings")

    except AssertionError as e:
        print(f"\n[FAIL] TEST FAILED: {e}")
        raise
    except Exception as e:
        print(f"\n[FAIL] UNEXPECTED ERROR: {e}")
        raise


if __name__ == "__main__":
    main()
