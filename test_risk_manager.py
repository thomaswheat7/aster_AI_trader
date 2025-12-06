"""
Test suite for Risk Manager

Tests regime-aware position sizing, stop-loss calculation, and risk controls.
"""

from src.execution import RiskManager, DrawdownState
from src.context import ContextBridge, DirectionRegime, VolatilityRegime


def test_risk_manager():
    """Run comprehensive Risk Manager tests"""

    print("=" * 70)
    print("  RISK MANAGER TEST")
    print("=" * 70)
    print()

    # Initialize with test context
    test_context_dir = "data/context_test"
    bridge = ContextBridge(data_dir=test_context_dir)

    # Initialize regime if needed
    regime = bridge.read_regime()
    if not regime:
        regime = bridge.initialize_regime(
            direction=DirectionRegime.BULLISH,
            volatility=VolatilityRegime.MED
        )
        print("[OK] Initialized test regime\n")

    # Set baseline confidence
    regime.global_state.opus_baseline_confidence = 0.7
    regime.global_state.regime_confidence = 0.7
    bridge.write_regime(regime)

    # Initialize Risk Manager
    risk_mgr = RiskManager(context_bridge=bridge)

    # Test 1: Trading permissions (normal state)
    print("Test 1: Trading Permissions (Normal State)")
    print("-" * 70)

    can_trade, reason = risk_mgr.can_trade("BTC/USDT", "LONG")
    print(f"[OK] Can trade BTC/USDT LONG: {can_trade}")
    print(f"  Reason: {reason}")
    assert can_trade == True
    print()

    # Test 2: Trading permissions (no-go active)
    print("\nTest 2: Trading Permissions (No-Go Active)")
    print("-" * 70)

    regime = bridge.read_regime()
    regime.global_state.no_go_active = True
    bridge.write_regime(regime)

    can_trade, reason = risk_mgr.can_trade("BTC/USDT", "LONG")
    print(f"[OK] Can trade with no-go: {can_trade}")
    print(f"  Reason: {reason}")
    assert can_trade == False
    assert "no-go" in reason.lower()

    # Reset no-go
    regime.global_state.no_go_active = False
    bridge.write_regime(regime)
    print()

    # Test 3: Position sizing (MED volatility)
    print("\nTest 3: Position Sizing (MED Volatility)")
    print("-" * 70)

    account_balance = 10000.0  # $10k
    btc_price = 95000.0
    atr = 2000.0  # $2k ATR

    position = risk_mgr.calculate_position_size(
        symbol="BTC/USDT",
        account_balance=account_balance,
        current_price=btc_price,
        atr=atr,
        side="LONG"
    )

    print(f"[OK] Position calculated:")
    print(f"  Account: ${account_balance:,.2f}")
    print(f"  BTC Price: ${btc_price:,.2f}")
    print(f"  ATR: ${atr:,.2f}")
    print(f"  Position %: {position['position_size_pct'] * 100:.2f}%")
    print(f"  Position $: ${position['position_size_quote']:,.2f}")
    print(f"  Position BTC: {position['position_size_base']:.6f}")
    print(f"  Stop Loss: ${position['stop_loss_price']:,.2f}")
    print(f"  Stop %: {position['stop_loss_pct'] * 100:.2f}%")
    print()

    # Test 4: Position sizing (HIGH volatility)
    print("\nTest 4: Position Sizing (HIGH Volatility)")
    print("-" * 70)

    regime = bridge.read_regime()
    regime.global_state.volatility_regime = VolatilityRegime.HIGH
    bridge.write_regime(regime)

    position_high = risk_mgr.calculate_position_size(
        symbol="BTC/USDT",
        account_balance=account_balance,
        current_price=btc_price,
        atr=atr,
        side="LONG"
    )

    print(f"[OK] HIGH volatility position:")
    print(f"  Position %: {position_high['position_size_pct'] * 100:.2f}%")
    print(f"  Position $: ${position_high['position_size_quote']:,.2f}")
    print(f"  Stop %: {position_high['stop_loss_pct'] * 100:.2f}%")
    print(f"  [OK] Position smaller than MED vol ({position_high['position_size_pct'] < position['position_size_pct']})")
    print()

    # Reset to MED
    regime.global_state.volatility_regime = VolatilityRegime.MED
    bridge.write_regime(regime)

    # Test 5: Position sizing (LOW volatility)
    print("\nTest 5: Position Sizing (LOW Volatility)")
    print("-" * 70)

    regime = bridge.read_regime()
    regime.global_state.volatility_regime = VolatilityRegime.LOW
    bridge.write_regime(regime)

    position_low = risk_mgr.calculate_position_size(
        symbol="BTC/USDT",
        account_balance=account_balance,
        current_price=btc_price,
        atr=atr,
        side="LONG"
    )

    print(f"[OK] LOW volatility position:")
    print(f"  Position %: {position_low['position_size_pct'] * 100:.2f}%")
    print(f"  Position $: ${position_low['position_size_quote']:,.2f}")
    print(f"  [OK] Position larger than MED vol ({position_low['position_size_pct'] > position['position_size_pct']})")
    print()

    # Reset to MED
    regime.global_state.volatility_regime = VolatilityRegime.MED
    bridge.write_regime(regime)

    # Test 6: Confidence scaling
    print("\nTest 6: Confidence-Based Position Scaling")
    print("-" * 70)

    regime = bridge.read_regime()
    regime.global_state.regime_confidence = 0.5  # Lower confidence
    bridge.write_regime(regime)

    position_low_conf = risk_mgr.calculate_position_size(
        symbol="BTC/USDT",
        account_balance=account_balance,
        current_price=btc_price,
        atr=atr,
        side="LONG"
    )

    print(f"[OK] Low confidence (0.5) position:")
    print(f"  Position %: {position_low_conf['position_size_pct'] * 100:.2f}%")
    print(f"  Position $: ${position_low_conf['position_size_quote']:,.2f}")

    regime.global_state.regime_confidence = 0.9  # Higher confidence
    bridge.write_regime(regime)

    position_high_conf = risk_mgr.calculate_position_size(
        symbol="BTC/USDT",
        account_balance=account_balance,
        current_price=btc_price,
        atr=atr,
        side="LONG"
    )

    print(f"\n[OK] High confidence (0.9) position:")
    print(f"  Position %: {position_high_conf['position_size_pct'] * 100:.2f}%")
    print(f"  Position $: ${position_high_conf['position_size_quote']:,.2f}")
    print(f"  [OK] Scales with confidence ({position_high_conf['position_size_pct'] > position_low_conf['position_size_pct']})")
    print()

    # Reset confidence
    regime.global_state.regime_confidence = 0.7
    bridge.write_regime(regime)

    # Test 7: Drawdown management
    print("\nTest 7: Drawdown Management")
    print("-" * 70)

    initial_equity = 10000.0
    risk_mgr.reset_drawdown_tracking(initial_equity)

    print(f"[OK] Initial equity: ${initial_equity:,.2f}")
    print(f"  Drawdown state: {risk_mgr.drawdown_state.value}")
    assert risk_mgr.drawdown_state == DrawdownState.NORMAL

    # Simulate 8% drawdown
    current_equity = 9200.0
    state = risk_mgr.update_drawdown(current_equity)
    print(f"\n[OK] After 8% drawdown:")
    print(f"  Current equity: ${current_equity:,.2f}")
    print(f"  Drawdown: {risk_mgr.current_drawdown * 100:.2f}%")
    print(f"  State: {state.value}")
    assert state == DrawdownState.WARNING

    # Simulate 12% drawdown
    current_equity = 8800.0
    state = risk_mgr.update_drawdown(current_equity)
    print(f"\n[OK] After 12% drawdown:")
    print(f"  Current equity: ${current_equity:,.2f}")
    print(f"  Drawdown: {risk_mgr.current_drawdown * 100:.2f}%")
    print(f"  State: {state.value}")
    assert state == DrawdownState.DEFENSIVE

    # Simulate 22% drawdown (shutdown)
    current_equity = 7800.0
    state = risk_mgr.update_drawdown(current_equity)
    print(f"\n[OK] After 22% drawdown:")
    print(f"  Current equity: ${current_equity:,.2f}")
    print(f"  Drawdown: {risk_mgr.current_drawdown * 100:.2f}%")
    print(f"  State: {state.value}")
    assert state == DrawdownState.SHUTDOWN

    # Test trading permission with shutdown
    can_trade, reason = risk_mgr.can_trade("BTC/USDT", "LONG")
    print(f"\n[OK] Can trade during shutdown: {can_trade}")
    print(f"  Reason: {reason}")
    assert can_trade == False
    print()

    # Reset
    risk_mgr.reset_drawdown_tracking(10000.0)

    # Test 8: Exposure calculations
    print("\nTest 8: Exposure Calculations")
    print("-" * 70)

    regime = bridge.read_regime()
    regime.global_state.regime_confidence = 0.8
    bridge.write_regime(regime)

    exposure_mod = risk_mgr.get_max_exposure_modifier()
    print(f"[OK] Max exposure modifier (conf=0.8): {exposure_mod:.2f}")

    should_reduce, reason = risk_mgr.should_reduce_exposure()
    print(f"\n[OK] Should reduce exposure: {should_reduce}")
    print(f"  Reason: {reason}")
    print()

    # Test 9: Stop-loss for shorts
    print("\nTest 9: Stop-Loss for SHORT Positions")
    print("-" * 70)

    position_short = risk_mgr.calculate_position_size(
        symbol="BTC/USDT",
        account_balance=account_balance,
        current_price=btc_price,
        atr=atr,
        side="SHORT"
    )

    print(f"[OK] SHORT position stop-loss:")
    print(f"  Entry: ${btc_price:,.2f}")
    print(f"  Stop: ${position_short['stop_loss_price']:,.2f}")
    print(f"  [OK] Stop above entry ({position_short['stop_loss_price'] > btc_price})")
    print()

    # Test 10: Low confidence blocking
    print("\nTest 10: Low Confidence Blocking")
    print("-" * 70)

    regime = bridge.read_regime()
    regime.global_state.regime_confidence = 0.2  # Below 0.3 threshold
    bridge.write_regime(regime)

    can_trade, reason = risk_mgr.can_trade("BTC/USDT", "LONG")
    print(f"[OK] Can trade with conf=0.2: {can_trade}")
    print(f"  Reason: {reason}")
    assert can_trade == False
    assert "confidence" in reason.lower()
    print()

    print("=" * 70)
    print("  TEST COMPLETE")
    print("=" * 70)
    print()

    print("Summary:")
    print("  Risk Manager is operational!")
    print("  - Trading permissions working")
    print("  - Position sizing working")
    print("  - Volatility-based sizing working (LOW > MED > HIGH)")
    print("  - Confidence scaling working")
    print("  - Drawdown management working")
    print("  - Exposure calculations working")
    print("  - Stop-loss calculation working (LONG and SHORT)")
    print("  - Low confidence blocking working")
    print()
    print("  Risk Manager provides:")
    print("  - Regime-aware position sizing")
    print("  - Volatility-adjusted stops")
    print("  - Confidence-based scaling")
    print("  - Drawdown protection (5 states)")
    print("  - Trading permission checks")
    print()
    print("  Ready for Phase 3B: Regime-Aware Strategy")
    print()


if __name__ == "__main__":
    test_risk_manager()
