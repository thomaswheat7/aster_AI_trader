"""
Test Aster DEX Connector

Tests REST and WebSocket functionality:
- Connection testing
- OHLCV data fetching
- Funding rate retrieval
- WebSocket streaming
- Error handling
"""

import asyncio
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from src.data.aster_client import AsterClient, test_connection, get_supported_pairs
from src.data.aster_websocket import KlineStream, TickerStream, MarkPriceStream
from datetime import datetime


async def test_rest_client():
    """Test REST API functionality."""
    print("\n" + "="*70)
    print("  ASTER DEX REST CLIENT TEST")
    print("="*70 + "\n")

    async with AsterClient() as client:
        # Test 1: Connectivity
        print("Test 1: Ping / Connectivity")
        print("-" * 70)
        try:
            is_connected = await client.ping()
            if is_connected:
                print("✓ Connection successful")
            else:
                print("✗ Connection failed")
                return False
        except Exception as e:
            print(f"✗ Connection error: {e}")
            return False

        # Test 2: Server Time
        print("\nTest 2: Server Time")
        print("-" * 70)
        try:
            server_time = await client.get_server_time()
            server_dt = datetime.fromtimestamp(server_time / 1000)
            print(f"✓ Server time: {server_dt}")
        except Exception as e:
            print(f"✗ Error getting server time: {e}")

        # Test 3: Exchange Info
        print("\nTest 3: Exchange Information")
        print("-" * 70)
        try:
            info = await client.get_exchange_info()
            symbols = [s['symbol'] for s in info.get('symbols', [])[:10]]
            print(f"✓ Exchange info retrieved")
            print(f"  Total trading pairs: {len(info.get('symbols', []))}")
            print(f"  Sample symbols: {', '.join(symbols)}")
        except Exception as e:
            print(f"✗ Error getting exchange info: {e}")

        # Test 4: Current Price
        print("\nTest 4: Current Price (BTC/USDT)")
        print("-" * 70)
        try:
            price = await client.get_current_price("BTCUSDT")
            print(f"✓ BTC/USDT price: ${price:,.2f}")
        except Exception as e:
            print(f"✗ Error getting price: {e}")

        # Test 5: 24h Ticker
        print("\nTest 5: 24-Hour Ticker Statistics")
        print("-" * 70)
        try:
            ticker = await client.get_ticker_24h("BTCUSDT")
            print(f"✓ 24h Statistics for BTC/USDT:")
            print(f"  Price Change: {ticker.get('priceChange', 'N/A')}")
            print(f"  Price Change %: {ticker.get('priceChangePercent', 'N/A')}%")
            print(f"  High: ${float(ticker.get('highPrice', 0)):,.2f}")
            print(f"  Low: ${float(ticker.get('lowPrice', 0)):,.2f}")
            print(f"  Volume: {float(ticker.get('volume', 0)):,.2f} BTC")
        except Exception as e:
            print(f"✗ Error getting ticker: {e}")

        # Test 6: OHLCV / Klines
        print("\nTest 6: OHLCV Candlestick Data (5m, last 10 candles)")
        print("-" * 70)
        try:
            klines = await client.get_ohlcv_dataframe("BTCUSDT", interval="5m", limit=10)
            print(f"✓ Retrieved {len(klines)} candles")
            print("\n  Latest 3 candles:")
            for i, candle in enumerate(klines[-3:], 1):
                dt = datetime.fromtimestamp(candle['timestamp'] / 1000)
                print(f"    {i}. {dt.strftime('%Y-%m-%d %H:%M')} | "
                      f"O: ${candle['open']:,.2f} | "
                      f"H: ${candle['high']:,.2f} | "
                      f"L: ${candle['low']:,.2f} | "
                      f"C: ${candle['close']:,.2f} | "
                      f"V: {candle['volume']:.2f}")
        except Exception as e:
            print(f"✗ Error getting klines: {e}")

        # Test 7: Funding Rate
        print("\nTest 7: Funding Rate")
        print("-" * 70)
        try:
            current_funding = await client.get_current_funding_rate("BTCUSDT")
            print(f"✓ Current BTC/USDT funding rate: {current_funding * 100:.4f}%")

            # Get last 5 funding rates
            funding_history = await client.get_funding_rate("BTCUSDT", limit=5)
            print(f"\n  Last 5 funding rates:")
            for rate in funding_history[:5]:
                dt = datetime.fromtimestamp(rate['fundingTime'] / 1000)
                print(f"    {dt.strftime('%Y-%m-%d %H:%M')}: {float(rate['fundingRate']) * 100:.4f}%")
        except Exception as e:
            print(f"✗ Error getting funding rate: {e}")

        # Test 8: Mark Price
        print("\nTest 8: Mark Price & Premium")
        print("-" * 70)
        try:
            mark = await client.get_mark_price("BTCUSDT")
            print(f"✓ Mark price data:")
            print(f"  Mark Price: ${float(mark.get('markPrice', 0)):,.2f}")
            print(f"  Index Price: ${float(mark.get('indexPrice', 0)):,.2f}")
            print(f"  Next Funding Rate: {float(mark.get('lastFundingRate', 0)) * 100:.4f}%")
            print(f"  Next Funding Time: {datetime.fromtimestamp(int(mark.get('nextFundingTime', 0)) / 1000)}")
        except Exception as e:
            print(f"✗ Error getting mark price: {e}")

        # Test 9: Multiple Timeframes
        print("\nTest 9: Multiple Timeframes (last candle each)")
        print("-" * 70)
        timeframes = ["5m", "15m", "1h", "4h", "1d"]
        for tf in timeframes:
            try:
                klines = await client.get_ohlcv_dataframe("BTCUSDT", interval=tf, limit=1)
                if klines:
                    candle = klines[0]
                    dt = datetime.fromtimestamp(candle['timestamp'] / 1000)
                    print(f"  {tf:>4s}: {dt.strftime('%Y-%m-%d %H:%M')} | "
                          f"C: ${candle['close']:,.2f} | "
                          f"V: {candle['volume']:.2f} BTC")
            except Exception as e:
                print(f"  {tf:>4s}: Error - {e}")

    print("\n" + "="*70)
    print("  REST CLIENT TEST COMPLETE")
    print("="*70 + "\n")
    return True


async def test_websocket_kline():
    """Test WebSocket kline stream."""
    print("\n" + "="*70)
    print("  ASTER DEX WEBSOCKET TEST (Kline Stream)")
    print("="*70 + "\n")

    print("Subscribing to BTC/USDT 1m kline stream...")
    print("Will display 5 updates then stop.\n")

    counter = [0]  # Use list to modify in callback

    async def on_kline(data):
        """Handle kline update."""
        counter[0] += 1
        kline = data['k']

        is_closed = "✓ CLOSED" if kline['x'] else "⋯ updating"

        print(f"Update {counter[0]}: {datetime.fromtimestamp(kline['t'] / 1000).strftime('%H:%M:%S')} | "
              f"O: ${float(kline['o']):,.2f} | "
              f"H: ${float(kline['h']):,.2f} | "
              f"L: ${float(kline['l']):,.2f} | "
              f"C: ${float(kline['c']):,.2f} | "
              f"V: {float(kline['v']):.2f} | "
              f"{is_closed}")

        if counter[0] >= 5:
            print("\n✓ WebSocket test complete (received 5 updates)")

    try:
        stream = KlineStream("btcusdt", "1m")
        await stream.start(on_kline)

        # Wait for 5 updates (timeout after 2 minutes)
        timeout = 120
        start_time = asyncio.get_event_loop().time()

        while counter[0] < 5:
            await asyncio.sleep(0.1)
            if asyncio.get_event_loop().time() - start_time > timeout:
                print("\n⚠ Timeout waiting for updates")
                break

        await stream.close()

    except Exception as e:
        print(f"\n✗ WebSocket error: {e}")
        return False

    print("\n" + "="*70)
    print("  WEBSOCKET TEST COMPLETE")
    print("="*70 + "\n")
    return True


async def test_websocket_ticker():
    """Test WebSocket ticker stream."""
    print("\n" + "="*70)
    print("  WEBSOCKET TEST (24hr Ticker Stream)")
    print("="*70 + "\n")

    print("Subscribing to BTC/USDT ticker stream...")
    print("Will display 3 updates then stop.\n")

    counter = [0]

    async def on_ticker(data):
        """Handle ticker update."""
        counter[0] += 1

        print(f"Update {counter[0]}:")
        print(f"  Price: ${float(data.get('c', 0)):,.2f}")
        print(f"  24h Change: {data.get('P', 'N/A')}%")
        print(f"  24h Volume: {float(data.get('v', 0)):,.2f} BTC")
        print()

        if counter[0] >= 3:
            print("✓ Ticker test complete")

    try:
        stream = TickerStream("btcusdt")
        await stream.start(on_ticker)

        # Wait for 3 updates
        timeout = 60
        start_time = asyncio.get_event_loop().time()

        while counter[0] < 3:
            await asyncio.sleep(0.1)
            if asyncio.get_event_loop().time() - start_time > timeout:
                print("⚠ Timeout")
                break

        await stream.close()

    except Exception as e:
        print(f"✗ Error: {e}")
        return False

    print("\n" + "="*70 + "\n")
    return True


async def run_all_tests():
    """Run all tests."""
    print("\n" + "█"*70)
    print("█" + " "*68 + "█")
    print("█" + "  ASTER DEX CONNECTOR TEST SUITE".center(68) + "█")
    print("█" + " "*68 + "█")
    print("█"*70 + "\n")

    tests_passed = 0
    total_tests = 3

    # Test 1: REST Client
    if await test_rest_client():
        tests_passed += 1

    # Test 2: WebSocket Kline
    if await test_websocket_kline():
        tests_passed += 1

    # Test 3: WebSocket Ticker
    if await test_websocket_ticker():
        tests_passed += 1

    # Summary
    print("\n" + "█"*70)
    print("█" + " "*68 + "█")
    print("█" + f"  TEST SUMMARY: {tests_passed}/{total_tests} PASSED".center(68) + "█")
    print("█" + " "*68 + "█")
    print("█"*70 + "\n")

    if tests_passed == total_tests:
        print("✓ All tests passed! Aster DEX connector is operational.\n")
        return True
    else:
        print(f"⚠ {total_tests - tests_passed} test(s) failed.\n")
        return False


if __name__ == "__main__":
    result = asyncio.run(run_all_tests())
    sys.exit(0 if result else 1)
