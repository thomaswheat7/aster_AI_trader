"""
Market Data Storage Test

Tests the market data storage module:
- Database initialization
- OHLCV storage and retrieval
- Funding rate storage and retrieval
- Ticker storage
- Mark price storage
- Database statistics
- Integration with Aster DEX client
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from src.data.market_storage import MarketDataStorage
from src.data.aster_client import AsterClient
from src.data.coinapi_client import CoinAPIClient
from datetime import datetime, timedelta


async def test_market_storage():
    """Test market data storage module."""
    print("\n" + "="*70)
    print("  MARKET DATA STORAGE TEST")
    print("="*70 + "\n")

    # Initialize storage
    storage = MarketDataStorage()

    # Test 1: Database initialization
    print("Test 1: Database Initialization")
    print("-" * 70)
    print(f"[OK] Database initialized: {storage.db_path}\n")

    # Test 2: Fetch and store OHLCV data from Aster DEX
    print("\nTest 2: Fetch and Store OHLCV Data")
    print("-" * 70)
    try:
        async with AsterClient() as client:
            print("Fetching OHLCV data from Aster DEX...\n")

            # Test with multiple timeframes
            test_pairs = [
                ("BTCUSDT", "5m", 100),
                ("BTCUSDT", "1h", 50),
                ("ASTERUSDT", "5m", 100)
            ]

            for symbol, timeframe, limit in test_pairs:
                print(f"  Fetching {symbol} {timeframe} (limit {limit})...")
                candles = await client.get_klines(
                    symbol=symbol,
                    interval=timeframe,
                    limit=limit
                )

                if candles:
                    stored = storage.store_ohlcv(symbol, timeframe, candles)
                    print(f"  [OK] Stored {stored} candles for {symbol} {timeframe}\n")
                else:
                    print(f"  [WARN] No candles returned for {symbol} {timeframe}\n")

    except Exception as e:
        print(f"[ERROR] Error: {e}")
        import traceback
        traceback.print_exc()

    # Test 3: Retrieve OHLCV data
    print("\nTest 3: Retrieve OHLCV Data")
    print("-" * 70)
    try:
        symbol = "BTCUSDT"
        timeframe = "5m"

        # Get latest 5 candles
        candles = storage.get_ohlcv(symbol, timeframe, limit=5)

        if candles:
            print(f"[OK] Retrieved {len(candles)} recent candles for {symbol} {timeframe}:\n")
            for i, candle in enumerate(candles, 1):
                open_time_dt = datetime.fromtimestamp(candle['open_time'] / 1000)
                print(f"  {i}. {open_time_dt.strftime('%Y-%m-%d %H:%M')}")
                print(f"     O: ${candle['open']:,.2f} | H: ${candle['high']:,.2f} | "
                      f"L: ${candle['low']:,.2f} | C: ${candle['close']:,.2f}")
                print(f"     Volume: {candle['volume']:,.2f}\n")

            # Get latest candle
            latest = storage.get_latest_candle(symbol, timeframe)
            if latest:
                print(f"  Latest candle close: ${latest['close']:,.2f}")
        else:
            print("  [WARN] No candles found")

    except Exception as e:
        print(f"[ERROR] Error: {e}")

    # Test 4: Fetch and store funding rates
    print("\n\nTest 4: Fetch and Store Funding Rates")
    print("-" * 70)
    try:
        async with AsterClient() as client:
            print("Fetching funding rates from Aster DEX...\n")

            symbols = ["BTCUSDT", "ASTERUSDT"]

            for symbol in symbols:
                print(f"  Fetching funding rates for {symbol}...")
                funding_data = await client.get_funding_rate(symbol=symbol, limit=50)

                if funding_data:
                    stored = storage.store_funding_rates(symbol, funding_data)
                    print(f"  [OK] Stored {stored} funding rate entries for {symbol}\n")
                else:
                    print(f"  [WARN] No funding data returned for {symbol}\n")

    except Exception as e:
        print(f"[ERROR] Error: {e}")

    # Test 5: Retrieve funding rates
    print("\nTest 5: Retrieve Funding Rates")
    print("-" * 70)
    try:
        symbol = "BTCUSDT"
        rates = storage.get_funding_rates(symbol, limit=5)

        if rates:
            print(f"[OK] Retrieved {len(rates)} recent funding rates for {symbol}:\n")
            for i, rate in enumerate(rates, 1):
                funding_time_dt = datetime.fromtimestamp(rate['funding_time'] / 1000)
                funding_pct = rate['funding_rate'] * 100
                print(f"  {i}. {funding_time_dt.strftime('%Y-%m-%d %H:%M')}")
                print(f"     Funding Rate: {funding_pct:.4f}%")
                if rate['mark_price']:
                    print(f"     Mark Price: ${rate['mark_price']:,.2f}")
                print()
        else:
            print("  [WARN] No funding rates found")

    except Exception as e:
        print(f"[ERROR] Error: {e}")

    # Test 6: Store and retrieve tickers
    print("\nTest 6: Store and Retrieve Tickers")
    print("-" * 70)
    try:
        async with AsterClient() as client:
            print("Fetching current prices from Aster DEX...\n")

            # Get ticker for BTC
            tickers = await client.get_ticker_price(symbol="BTCUSDT")

            if tickers:
                ticker = tickers[0] if isinstance(tickers, list) else tickers
                ticker_data = {
                    'price': float(ticker.get('price', 0)),
                    'timestamp': int(datetime.utcnow().timestamp() * 1000)
                }

                success = storage.store_ticker("BTCUSDT", ticker_data)
                if success:
                    print(f"  [OK] Stored ticker for BTCUSDT: ${ticker_data['price']:,.2f}\n")
                else:
                    print("  [WARN] Ticker not stored (may be duplicate)\n")

    except Exception as e:
        print(f"[ERROR] Error: {e}")

    # Test 7: Database statistics
    print("\nTest 7: Database Statistics")
    print("-" * 70)
    try:
        stats = storage.get_database_stats()

        print(f"[OK] Database Statistics:\n")
        print(f"  OHLCV Data:")
        print(f"    Total candles: {stats['ohlcv_total']}")
        if stats['ohlcv_breakdown']:
            print(f"    Breakdown:")
            for item in stats['ohlcv_breakdown']:
                print(f"      • {item['symbol']} {item['timeframe']}: {item['count']} candles")
        print()

        print(f"  Funding Rates:")
        print(f"    Total entries: {stats['funding_rates_total']}")
        if stats['funding_rates_breakdown']:
            print(f"    Breakdown:")
            for symbol, count in stats['funding_rates_breakdown'].items():
                print(f"      • {symbol}: {count} entries")
        print()

        print(f"  Tickers: {stats['tickers_total']} entries")
        print(f"  Mark Prices: {stats['mark_prices_total']} entries")
        print()

        print(f"  CoinAPI Indexes:")
        print(f"    Total entries: {stats['coinapi_indexes_total']}")
        if stats['coinapi_indexes_breakdown']:
            print(f"    Breakdown:")
            for index_name, count in stats['coinapi_indexes_breakdown'].items():
                print(f"      • {index_name}: {count} entries")
        print()

        print(f"  Economic Releases:")
        print(f"    Total releases: {stats['economic_releases_total']}")
        if stats['economic_releases_breakdown']:
            print(f"    Breakdown:")
            for impact, count in stats['economic_releases_breakdown'].items():
                print(f"      • {impact}: {count} releases")
        print()

        print(f"  News Events (Haiku-flagged):")
        print(f"    Total events: {stats['news_events_total']}")
        if stats['news_events_breakdown']:
            print(f"    Breakdown:")
            for urgency, count in stats['news_events_breakdown'].items():
                print(f"      • {urgency}: {count} events")
        print()

        print(f"  Oracle Predictions:")
        print(f"    Total predictions: {stats['oracle_predictions_total']}")
        if stats['oracle_predictions_by_model']:
            print(f"    By model:")
            for model, count in stats['oracle_predictions_by_model'].items():
                print(f"      • {model}: {count} predictions")
        print(f"    With outcomes: {stats['oracle_predictions_with_outcomes']}")

    except Exception as e:
        print(f"[ERROR] Error: {e}")

    # Test 8: Time-range queries
    print("\n\nTest 8: Time-Range Queries")
    print("-" * 70)
    try:
        # Get candles from last 1 hour
        one_hour_ago = int((datetime.utcnow() - timedelta(hours=1)).timestamp() * 1000)
        now = int(datetime.utcnow().timestamp() * 1000)

        candles = storage.get_ohlcv(
            symbol="BTCUSDT",
            timeframe="5m",
            start_time=one_hour_ago,
            end_time=now,
            limit=100
        )

        print(f"[OK] Candles in last 1 hour for BTCUSDT 5m: {len(candles)}")

        if candles:
            oldest = datetime.fromtimestamp(candles[-1]['open_time'] / 1000)
            newest = datetime.fromtimestamp(candles[0]['open_time'] / 1000)
            print(f"  Time range: {oldest.strftime('%H:%M')} to {newest.strftime('%H:%M')}")

    except Exception as e:
        print(f"[ERROR] Error: {e}")

    # Test 9: CoinAPI Indexes Storage
    print("\n\nTest 9: Store and Retrieve CoinAPI Indexes")
    print("-" * 70)
    try:
        async with CoinAPIClient() as client:
            print("Fetching CoinAPI indexes (CAPIVIX, VWAP, PRIMKT)...\n")

            # Get all three indexes
            indexes = await client.get_all_btc_indexes(use_cache=False)

            for name, value in indexes.items():
                if value is not None:
                    # Get full data with timestamp
                    index_data = await client.get_index_current(
                        client.INDEXES[f"{name}_BTC"],
                        use_cache=False
                    )

                    success = storage.store_coinapi_index(
                        index_name=name,
                        value=value,
                        time_coinapi=index_data.get('time_coinapi')
                    )

                    if success:
                        print(f"  [OK] Stored {name}: {value:.2f}")

            # Get latest values
            print("\n  Latest CoinAPI index values:")
            latest = storage.get_latest_coinapi_indexes()
            for name, value in latest.items():
                print(f"    • {name}: {value:.2f}")

    except Exception as e:
        print(f"[ERROR] Error: {e}")
        import traceback
        traceback.print_exc()

    # Test 10: Economic Releases Storage (simulated)
    print("\n\nTest 10: Economic Releases Storage (Simulated)")
    print("-" * 70)
    try:
        print("Storing simulated HIGH/EXTREME impact releases...\n")

        # Simulate upcoming NFP release
        nfp_time = datetime.utcnow() + timedelta(days=5)
        success = storage.store_economic_release(
            release_id=10,
            release_name="Employment Situation (NFP)",
            impact="HIGH",
            scheduled_time=nfp_time,
            forecast_value=200.0,
            previous_value=180.5,
            description="Nonfarm payrolls"
        )

        if success:
            print("  [OK] Stored NFP release (HIGH impact)")

        # Simulate past CPI release with actual data
        cpi_time = datetime.utcnow() - timedelta(days=7)
        success = storage.store_economic_release(
            release_id=21,
            release_name="Consumer Price Index (CPI)",
            impact="HIGH",
            scheduled_time=cpi_time,
            actual_value=0.3,
            forecast_value=0.2,
            previous_value=0.4,
            description="Inflation measure"
        )

        if success:
            print("  [OK] Stored CPI release (HIGH impact)")

        # Simulate FOMC
        fomc_time = datetime.utcnow() + timedelta(days=15)
        success = storage.store_economic_release(
            release_id=18,
            release_name="FOMC Statement",
            impact="EXTREME",
            scheduled_time=fomc_time,
            description="Federal Reserve policy decision"
        )

        if success:
            print("  [OK] Stored FOMC release (EXTREME impact)")

        # Get HIGH impact releases
        print("\n  Recent HIGH impact releases:")
        high_releases = storage.get_economic_releases(impact="HIGH", limit=5)
        for rel in high_releases:
            print(f"    • {rel['release_name']}: {rel['scheduled_time']}")

    except Exception as e:
        print(f"[ERROR] Error: {e}")

    # Test 11: News Events Storage (simulated)
    print("\n\nTest 11: News Events Storage (Simulated Haiku Flags)")
    print("-" * 70)
    try:
        print("Storing simulated Haiku-flagged news events...\n")

        # Simulate BREAKING news
        success = storage.store_news_event(
            news_item_id=1,
            source="cointelegraph",
            title="SEC Approves Spot Bitcoin ETF",
            url="https://example.com/news1",
            published_at=datetime.utcnow(),
            sentiment_score=0.9,
            relevance_score=0.95,
            urgency="BREAKING",
            affected_assets=["BTC"],
            one_line_summary="SEC approves first spot Bitcoin ETF",
            escalated=True,
            escalation_reason="Regulatory approval - major market impact",
            escalation_model="haiku"
        )

        if success:
            print("  [OK] Stored BREAKING news event (escalated)")

        # Simulate HIGH urgency news
        success = storage.store_news_event(
            news_item_id=2,
            source="coindesk",
            title="Major Exchange Halts Withdrawals",
            url="https://example.com/news2",
            published_at=datetime.utcnow() - timedelta(hours=2),
            sentiment_score=-0.8,
            relevance_score=0.85,
            urgency="HIGH",
            affected_assets=["BTC", "SOL"],
            one_line_summary="Exchange suspends withdrawals citing technical issues",
            escalated=True,
            escalation_reason="Exchange risk - potential contagion",
            escalation_model="haiku"
        )

        if success:
            print("  [OK] Stored HIGH urgency news event (escalated)")

        # Get BREAKING/HIGH news
        print("\n  Recent BREAKING/HIGH urgency news:")
        breaking_news = storage.get_news_events(urgency="BREAKING", limit=5)
        high_news = storage.get_news_events(urgency="HIGH", limit=5)

        for event in breaking_news + high_news:
            print(f"    • [{event['urgency']}] {event['title'][:50]}...")
            print(f"      Sentiment: {event['sentiment_score']:.2f} | Relevance: {event['relevance_score']:.2f}")

    except Exception as e:
        print(f"[ERROR] Error: {e}")

    # Test 12: Oracle Predictions (NEW)
    print("\n\nTest 12: Oracle Predictions Storage")
    print("-" * 70)
    print("Storing simulated oracle predictions and outcomes...\n")

    try:
        # Store initial prediction
        prediction_time = datetime.utcnow() - timedelta(hours=12)

        success = storage.store_oracle_prediction(
            prediction_timestamp=prediction_time,
            ai_model="opus",
            analysis_period_hours=12,
            predicted_direction="BULLISH",
            predicted_volatility="MED",
            regime_confidence=0.75,
            btc_price=89300.0,
            capivix_value=51.2,
            funding_rate=0.015
        )

        if success:
            print("  [OK] Stored Opus prediction (BULLISH/MED, confidence 0.75)")

        # Update with actual outcome
        success = storage.update_oracle_outcome(
            prediction_timestamp=prediction_time,
            ai_model="opus",
            actual_direction="BULLISH",
            actual_volatility="HIGH",  # Was MED, became HIGH
            actual_price_change_pct=2.3,
            actual_realized_vol=52.8,
            direction_correct=True,
            volatility_correct=False,  # Predicted MED, was HIGH
            confidence_vs_reality="calibrated",
            news_escalations_count=1,
            news_impact_summary="SEC ETF approval caused vol spike",
            what_went_well="Correctly identified bullish direction",
            what_to_improve="Need to weight news escalations for vol predictions",
            regime_changes=["MED -> HIGH volatility at 14:35 UTC"]
        )

        if success:
            print("  [OK] Updated outcome (Direction: CORRECT, Volatility: WRONG)")

        # Store second prediction
        prediction_time2 = datetime.utcnow() - timedelta(hours=36)

        storage.store_oracle_prediction(
            prediction_timestamp=prediction_time2,
            ai_model="opus",
            analysis_period_hours=12,
            predicted_direction="RANGEBOUND",
            predicted_volatility="LOW",
            regime_confidence=0.65,
            btc_price=88500.0,
            capivix_value=42.0,
            funding_rate=0.008
        )

        storage.update_oracle_outcome(
            prediction_timestamp=prediction_time2,
            ai_model="opus",
            actual_direction="RANGEBOUND",
            actual_volatility="LOW",
            actual_price_change_pct=0.5,
            actual_realized_vol=38.2,
            direction_correct=True,
            volatility_correct=True,
            confidence_vs_reality="calibrated",
            news_escalations_count=0,
            news_impact_summary="No significant news",
            what_went_well="Both direction and volatility correct in quiet market",
            what_to_improve="Could increase confidence in quiet periods",
            regime_changes=[]
        )

        print("  [OK] Stored second prediction (both correct)")

        # Get accuracy stats
        print("\n  Calculating accuracy statistics...")
        stats = storage.get_oracle_accuracy_stats(ai_model="opus", days=20)

        print(f"\n  Oracle Accuracy (Opus, last 20 days):")
        print(f"    Total predictions: {stats['total_predictions']}")
        print(f"    Direction accuracy: {stats['direction_accuracy'] * 100:.1f}%")
        print(f"    Volatility accuracy: {stats['volatility_accuracy'] * 100:.1f}%")
        print(f"    Overall accuracy: {stats['overall_accuracy'] * 100:.1f}%")
        print(f"    Avg confidence: {stats['avg_confidence']:.2f}")
        print(f"    Predictions with news impact: {stats['predictions_with_news_impact']}")

        # Get recent predictions
        predictions = storage.get_oracle_predictions(
            ai_model="opus",
            only_with_outcomes=True,
            limit=5
        )

        print(f"\n  Recent predictions with outcomes: {len(predictions)}")

    except Exception as e:
        print(f"[ERROR] Error: {e}")
        import traceback
        traceback.print_exc()

    print("\n" + "="*70)
    print("  TEST COMPLETE")
    print("="*70 + "\n")

    print("Summary:")
    print("  If all tests passed, Phase 1E is complete!")
    print("  - Market data database operational")
    print("  - OHLCV storage working")
    print("  - Funding rate storage working")
    print("  - Ticker and mark price storage ready")
    print("  - CoinAPI indexes (CAPIVIX, VWAP, PRIMKT) stored")
    print("  - Economic releases (HIGH/EXTREME) logged")
    print("  - News events (Haiku-flagged) tracked")
    print("  - Oracle predictions tracking (NEW)")
    print("  - Time-range queries functional")
    print("  - Ready for AI intelligence layer (Phase 2)")
    print()


if __name__ == "__main__":
    asyncio.run(test_market_storage())
