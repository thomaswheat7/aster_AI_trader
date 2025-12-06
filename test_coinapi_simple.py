"""
Simple test for the three BTC indexes: CAPIVIX, VWAP, PRIMKT
Tests both current and historical data endpoints.
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from src.data.coinapi_client import CoinAPIClient
from datetime import datetime


async def test_all_indexes():
    """Test all three BTC indexes."""
    print("\n" + "="*70)
    print("  COINAPI BTC INDEXES TEST")
    print("="*70 + "\n")

    async with CoinAPIClient(cache_ttl=30) as client:
        print("Testing three BTC indexes: CAPIVIX, VWAP, PRIMKT\n")

        # Test 1: CAPIVIX Current
        print("Test 1: CAPIVIX BTC (Volatility Index) - Current")
        print("-" * 70)
        try:
            capivix = await client.get_capivix_btc(use_cache=False)
            print(f"✓ CAPIVIX BTC: {capivix:.2f}%")
            print(f"  (30-day expected volatility)")
        except Exception as e:
            print(f"✗ Error: {e}")

        # Test 2: VWAP Current
        print("\nTest 2: VWAP BTC (Volume-Weighted Average Price) - Current")
        print("-" * 70)
        try:
            vwap = await client.get_vwap_btc(use_cache=False)
            print(f"✓ VWAP BTC: ${vwap:,.2f}")
        except Exception as e:
            print(f"✗ Error: {e}")

        # Test 3: PRIMKT Current
        print("\nTest 3: PRIMKT BTC (Principal Market Price) - Current")
        print("-" * 70)
        try:
            primkt = await client.get_primkt_btc(use_cache=False)
            print(f"✓ PRIMKT BTC: ${primkt:,.2f}")
        except Exception as e:
            print(f"✗ Error: {e}")

        # Test 4: All at once
        print("\nTest 4: All BTC Indexes Together")
        print("-" * 70)
        try:
            all_indexes = await client.get_all_btc_indexes(use_cache=False)
            print("✓ Retrieved all indexes:")
            for name, value in all_indexes.items():
                if value is not None:
                    if name == "CAPIVIX":
                        print(f"  {name}: {value:.2f}%")
                    else:
                        print(f"  {name}: ${value:,.2f}")
                else:
                    print(f"  {name}: Error")
        except Exception as e:
            print(f"✗ Error: {e}")

        # Test 5: Historical CAPIVIX
        print("\nTest 5: CAPIVIX Historical Data (last 5 entries)")
        print("-" * 70)
        try:
            hist_data = await client.get_index_history(
                client.INDEXES["CAPIVIX_BTC"],
                limit=5
            )
            if hist_data:
                print(f"✓ Retrieved {len(hist_data)} historical entries:")
                for i, entry in enumerate(hist_data, 1):
                    time_str = entry.get('time_coinapi', 'Unknown')
                    value = entry.get('value', 0)
                    try:
                        dt = datetime.fromisoformat(time_str.replace('Z', '+00:00'))
                        time_display = dt.strftime('%Y-%m-%d %H:%M')
                    except:
                        time_display = time_str
                    print(f"  {i}. {time_display}: {value:.2f}%")
            else:
                print("⚠ No historical data returned")
        except Exception as e:
            print(f"✗ Error: {e}")

        # Test 6: Historical VWAP
        print("\nTest 6: VWAP Historical Data (last 5 entries)")
        print("-" * 70)
        try:
            hist_data = await client.get_index_history(
                client.INDEXES["VWAP_BTC"],
                limit=5
            )
            if hist_data:
                print(f"✓ Retrieved {len(hist_data)} historical entries:")
                for i, entry in enumerate(hist_data, 1):
                    time_str = entry.get('time_coinapi', 'Unknown')
                    value = entry.get('value', 0)
                    try:
                        dt = datetime.fromisoformat(time_str.replace('Z', '+00:00'))
                        time_display = dt.strftime('%Y-%m-%d %H:%M')
                    except:
                        time_display = time_str
                    print(f"  {i}. {time_display}: ${value:,.2f}")
            else:
                print("⚠ No historical data returned")
        except Exception as e:
            print(f"✗ Error: {e}")

        # Test 7: Historical PRIMKT
        print("\nTest 7: PRIMKT Historical Data (last 5 entries)")
        print("-" * 70)
        try:
            hist_data = await client.get_index_history(
                client.INDEXES["PRIMKT_BTC"],
                limit=5
            )
            if hist_data:
                print(f"✓ Retrieved {len(hist_data)} historical entries:")
                for i, entry in enumerate(hist_data, 1):
                    time_str = entry.get('time_coinapi', 'Unknown')
                    value = entry.get('value', 0)
                    try:
                        dt = datetime.fromisoformat(time_str.replace('Z', '+00:00'))
                        time_display = dt.strftime('%Y-%m-%d %H:%M')
                    except:
                        time_display = time_str
                    print(f"  {i}. {time_display}: ${value:,.2f}")
            else:
                print("⚠ No historical data returned")
        except Exception as e:
            print(f"✗ Error: {e}")

        # Test 8: Volatility regime classification
        print("\nTest 8: Volatility Regime Classification")
        print("-" * 70)
        try:
            capivix = await client.get_capivix_btc()

            if capivix < 30:
                regime = "LOW"
                action = "Larger positions, tighter stops"
            elif capivix < 50:
                regime = "MEDIUM"
                action = "Standard position sizing"
            elif capivix < 70:
                regime = "HIGH"
                action = "Reduce size, widen stops"
            else:
                regime = "EXTREME"
                action = "Minimal exposure or sit out"

            print(f"✓ Current BTC CAPIVIX: {capivix:.2f}%")
            print(f"  Volatility Regime: {regime}")
            print(f"  Trading Action: {action}")
        except Exception as e:
            print(f"✗ Error: {e}")

    print("\n" + "="*70)
    print("  TEST COMPLETE")
    print("="*70 + "\n")

    print("Summary:")
    print("  If all tests passed, Phase 1B is complete!")
    print("  - CAPIVIX: Volatility index for regime classification")
    print("  - VWAP: Volume-weighted price reference")
    print("  - PRIMKT: Principal market price reference")
    print("  - Historical data: Available for all three indexes")
    print()


if __name__ == "__main__":
    asyncio.run(test_all_indexes())
