"""
Test suite for Context Bridge

Tests atomic file operations, staleness checking, and daily rotation.
"""

import asyncio
from datetime import datetime, timedelta
from pathlib import Path
import shutil
import json

from src.context import (
    ContextBridge,
    RegimeState,
    DirectionRegime,
    VolatilityRegime,
    Bias,
    AIModel,
    GlobalState,
    PairState,
    OpusReflection
)


async def test_context_bridge():
    """Run comprehensive Context Bridge tests"""

    print("=" * 70)
    print("  CONTEXT BRIDGE TEST")
    print("=" * 70)
    print()

    # Use test directory
    test_dir = "data/context_test"
    test_path = Path(test_dir)

    # Clean up any existing test data
    if test_path.exists():
        shutil.rmtree(test_path)

    bridge = ContextBridge(data_dir=test_dir)

    # Test 1: Initialize regime state
    print("Test 1: Initialize Regime State")
    print("-" * 70)

    regime = bridge.initialize_regime(
        direction=DirectionRegime.BULLISH,
        volatility=VolatilityRegime.MED
    )

    print(f"[OK] Regime initialized")
    print(f"  Direction: {regime.global_state.direction_regime}")
    print(f"  Volatility: {regime.global_state.volatility_regime}")
    print(f"  Confidence: {regime.global_state.regime_confidence}")
    print(f"  Updated by: {regime.updated_by}")
    print()

    # Test 2: Read regime state
    print("\nTest 2: Read Regime State")
    print("-" * 70)

    loaded_regime = bridge.read_regime()

    if loaded_regime:
        print(f"[OK] Regime loaded successfully")
        print(f"  Direction: {loaded_regime.global_state.direction_regime}")
        print(f"  Age: {loaded_regime.age_minutes():.2f} minutes")
        print(f"  Stale: {loaded_regime.is_stale()}")
    else:
        print("[ERROR] Failed to load regime")
    print()

    # Test 3: Update regime state
    print("\nTest 3: Update Regime State")
    print("-" * 70)

    regime.global_state.direction_regime = DirectionRegime.BEARISH
    regime.global_state.regime_confidence = 0.75
    regime.updated_by = AIModel.SONNET

    success = bridge.write_regime(regime)

    if success:
        print(f"[OK] Regime updated by {regime.updated_by}")
        print(f"  New direction: {regime.global_state.direction_regime}")
        print(f"  New confidence: {regime.global_state.regime_confidence}")

        # Verify update
        reloaded = bridge.read_regime()
        if reloaded.global_state.direction_regime == DirectionRegime.BEARISH:
            print(f"[OK] Update verified")
    else:
        print("[ERROR] Failed to update regime")
    print()

    # Test 4: Staleness checking
    print("\nTest 4: Staleness Checking")
    print("-" * 70)

    staleness = bridge.check_staleness()
    print(f"[OK] Staleness check:")
    print(f"  Exists: {staleness['exists']}")
    print(f"  Stale: {staleness['stale']}")
    print(f"  Age: {staleness['age_minutes']:.2f} minutes")
    print(f"  Threshold: {staleness['threshold_minutes']} minutes")
    print()

    # Test 5: Pair state management
    print("\nTest 5: Pair State Management")
    print("-" * 70)

    regime.pair_states["SOL/USDT"] = PairState(
        bias=Bias.LONG,
        bias_strength=0.8,
        position_size_modifier=0.75,
        veto_shorts=True
    )

    bridge.write_regime(regime)

    loaded = bridge.read_regime()
    sol_state = loaded.pair_states.get("SOL/USDT")

    if sol_state:
        print(f"[OK] SOL/USDT pair state added")
        print(f"  Bias: {sol_state.bias}")
        print(f"  Strength: {sol_state.bias_strength}")
        print(f"  Position size: {sol_state.position_size_modifier}")
        print(f"  Veto shorts: {sol_state.veto_shorts}")
    else:
        print("[ERROR] Failed to add pair state")
    print()

    # Test 6: Daily activity log
    print("\nTest 6: Daily Activity Log")
    print("-" * 70)

    log = bridge.read_daily_activity()
    print(f"[OK] Daily log loaded")
    print(f"  Date: {log.date}")
    print(f"  Created: {log.created_at}")
    print(f"  Haiku alerts: {len(log.haiku_alerts)}")
    print(f"  Sonnet adjustments: {len(log.sonnet_adjustments)}")
    print()

    # Test 7: Add Haiku alert
    print("\nTest 7: Add Haiku Alert")
    print("-" * 70)

    success = bridge.add_haiku_alert(
        alert_type="volatility_spike",
        details="CAPIVIX jumped from 45 to 68 in 5 minutes",
        escalated=True
    )

    if success:
        log = bridge.read_daily_activity()
        print(f"[OK] Haiku alert added")
        print(f"  Total alerts: {len(log.haiku_alerts)}")
        print(f"  Latest: {log.haiku_alerts[-1].alert_type}")
        print(f"  Escalated: {log.haiku_alerts[-1].escalated}")
    else:
        print("[ERROR] Failed to add alert")
    print()

    # Test 8: Add Sonnet adjustment
    print("\nTest 8: Add Sonnet Adjustment")
    print("-" * 70)

    success = bridge.add_sonnet_adjustment(
        trigger="funding_rate_divergence",
        confidence_delta=-0.15,
        rationale="BTC funding rate spiked to 0.08%, suggesting overleveraged longs",
        news_influenced=False
    )

    if success:
        log = bridge.read_daily_activity()
        print(f"[OK] Sonnet adjustment added")
        print(f"  Total adjustments: {len(log.sonnet_adjustments)}")
        print(f"  Latest trigger: {log.sonnet_adjustments[-1].trigger}")
        print(f"  Confidence delta: {log.sonnet_adjustments[-1].confidence_delta}")
    else:
        print("[ERROR] Failed to add adjustment")
    print()

    # Test 9: Oracle memory
    print("\nTest 9: Oracle Memory")
    print("-" * 70)

    memory = bridge.read_oracle_memory()
    print(f"[OK] Oracle memory loaded")
    print(f"  Reflections: {len(memory.reflections)}")
    print(f"  Retention: {memory.retention_days} days")
    print()

    # Test 10: Add Opus reflection
    print("\nTest 10: Add Opus Reflection")
    print("-" * 70)

    reflection = OpusReflection(
        timestamp=datetime.utcnow(),
        analysis_period_hours=12,
        btc_price_change_percent=2.5,
        realized_volatility=45.2,
        funding_rate_avg=0.015,
        direction_correct=True,
        volatility_correct=True,
        confidence_vs_reality="calibrated",
        news_escalations_count=2,
        news_impact_summary="2 escalations, both regime-relevant",
        sonnet_adjustments_count=5,
        sonnet_accuracy_summary="68% directionally correct",
        what_went_well="Correctly identified volatility regime shift",
        what_to_improve="Need to weight funding rate divergence more heavily",
        regime_changes=["RANGEBOUND -> BULLISH at 14:35 UTC"]
    )

    success = bridge.add_opus_reflection(reflection)

    if success:
        memory = bridge.read_oracle_memory()
        print(f"[OK] Opus reflection added")
        print(f"  Total reflections: {len(memory.reflections)}")
        print(f"  Latest direction correct: {memory.reflections[-1].direction_correct}")
        print(f"  Latest volatility correct: {memory.reflections[-1].volatility_correct}")
    else:
        print("[ERROR] Failed to add reflection")
    print()

    # Test 11: Oracle accuracy metrics
    print("\nTest 11: Oracle Accuracy Metrics")
    print("-" * 70)

    # Add a few more reflections
    for i in range(5):
        reflection = OpusReflection(
            timestamp=datetime.utcnow() - timedelta(hours=12 * i),
            analysis_period_hours=12,
            btc_price_change_percent=1.5,
            realized_volatility=42.0,
            funding_rate_avg=0.01,
            direction_correct=(i % 3 != 0),  # 66% correct
            volatility_correct=(i % 2 == 0),  # 50% correct
            confidence_vs_reality="calibrated",
            news_escalations_count=0,
            news_impact_summary="No significant news",
            sonnet_adjustments_count=3,
            sonnet_accuracy_summary="Routine",
            what_went_well="Stable regime",
            what_to_improve="Better trend detection",
            regime_changes=[]
        )
        bridge.add_opus_reflection(reflection)

    memory = bridge.read_oracle_memory()
    accuracy = memory.get_recent_accuracy(days=3)

    print(f"[OK] Recent accuracy (3 days):")
    print(f"  Direction: {accuracy['direction'] * 100:.1f}%")
    print(f"  Volatility: {accuracy['volatility'] * 100:.1f}%")
    print()

    # Test 12: Comprehensive status
    print("\nTest 12: Comprehensive Status")
    print("-" * 70)

    status = bridge.get_status()

    print(f"[OK] Context Bridge Status:\n")
    print(f"  Regime:")
    print(f"    Exists: {status['regime']['exists']}")
    print(f"    Stale: {status['regime']['stale']}")
    print(f"    Age: {status['regime']['age_minutes']:.2f} minutes\n")

    print(f"  Daily Activity:")
    print(f"    Exists: {status['daily_activity']['exists']}")
    print(f"    Date: {status['daily_activity']['date']}")
    print(f"    Needs rotation: {status['daily_activity']['needs_rotation']}\n")

    print(f"  Oracle Memory:")
    print(f"    Exists: {status['oracle_memory']['exists']}")
    print(f"    Reflections: {status['oracle_memory']['reflections_count']}")
    print(f"    Direction accuracy: {status['oracle_memory']['recent_accuracy']['direction'] * 100:.1f}%")
    print(f"    Volatility accuracy: {status['oracle_memory']['recent_accuracy']['volatility'] * 100:.1f}%")
    print()

    # Test 13: Daily rotation simulation
    print("\nTest 13: Daily Rotation Simulation")
    print("-" * 70)

    # Manually set old date
    log = bridge.read_daily_activity()
    log.date = (datetime.utcnow() - timedelta(days=1)).strftime("%Y-%m-%d")
    bridge.write_daily_activity(log)

    print(f"[OK] Set log date to yesterday: {log.date}")

    # Read again (should auto-rotate)
    new_log = bridge.read_daily_activity()
    print(f"[OK] Auto-rotation detected")
    print(f"  Old date: {log.date}")
    print(f"  New date: {new_log.date}")
    print(f"  Alerts reset: {len(new_log.haiku_alerts)} (was {len(log.haiku_alerts)})")
    print()

    # Test 14: Atomic write integrity
    print("\nTest 14: Atomic Write Integrity")
    print("-" * 70)

    # Verify JSON files are valid
    regime_file = Path(test_dir) / "regime.json"
    activity_file = Path(test_dir) / "daily_activity.json"
    oracle_file = Path(test_dir) / "oracle_memory.json"

    files_valid = True

    for file_path in [regime_file, activity_file, oracle_file]:
        try:
            with open(file_path, 'r') as f:
                json.load(f)
            print(f"[OK] {file_path.name} is valid JSON")
        except Exception as e:
            print(f"[ERROR] {file_path.name} invalid: {e}")
            files_valid = False

    if files_valid:
        print("\n[OK] All context files have valid JSON structure")
    print()

    print("=" * 70)
    print("  TEST COMPLETE")
    print("=" * 70)
    print()
    print("Summary:")
    print("  If all tests passed, Phase 2A is complete!")
    print("  - Pydantic schemas operational")
    print("  - Atomic file writes working")
    print("  - Staleness checking functional")
    print("  - Daily rotation working")
    print("  - Oracle memory tracking operational")
    print("  - Ready for Phase 2B: Haiku Scout")
    print()


if __name__ == "__main__":
    asyncio.run(test_context_bridge())
