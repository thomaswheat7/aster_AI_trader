"""
Market Data Storage Module

SQLite storage for market data and events:
- OHLCV candlestick data (multiple timeframes)
- Funding rate history
- Price tickers and mark prices
- CoinAPI volatility indexes (CAPIVIX, VWAP, PRIMKT)
- FRED economic releases (HIGH/EXTREME impact)
- Haiku-flagged news events

Database: market_data.db
Tables: ohlcv, funding_rates, tickers, mark_prices, coinapi_indexes,
        economic_releases, news_events
"""

import sqlite3
from typing import List, Dict, Optional, Any, Tuple
from datetime import datetime, timedelta
from pathlib import Path
import json

from config.settings import settings
from src.utils.logger import get_logger

logger = get_logger(__name__)


class MarketDataStorage:
    """SQLite storage for market data from Aster DEX."""

    def __init__(self, db_path: Optional[str] = None):
        """
        Initialize market data storage.

        Args:
            db_path: Path to SQLite database (defaults to data/market_data.db)
        """
        self.db_path = db_path or str(Path(settings.DATA_DIR) / "market_data.db")
        self._init_database()

    def _init_database(self):
        """Initialize SQLite database with market data tables."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Create OHLCV table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS ohlcv (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                symbol VARCHAR(20) NOT NULL,
                timeframe VARCHAR(5) NOT NULL,
                open_time BIGINT NOT NULL,
                close_time BIGINT NOT NULL,
                open DECIMAL(20, 8) NOT NULL,
                high DECIMAL(20, 8) NOT NULL,
                low DECIMAL(20, 8) NOT NULL,
                close DECIMAL(20, 8) NOT NULL,
                volume DECIMAL(20, 8) NOT NULL,
                quote_volume DECIMAL(20, 8),
                num_trades INTEGER,
                fetched_at DATETIME DEFAULT CURRENT_TIMESTAMP,

                UNIQUE(symbol, timeframe, open_time)
            )
        """)

        # Create funding rates table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS funding_rates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                symbol VARCHAR(20) NOT NULL,
                funding_time BIGINT NOT NULL,
                funding_rate DECIMAL(10, 8) NOT NULL,
                mark_price DECIMAL(20, 8),
                fetched_at DATETIME DEFAULT CURRENT_TIMESTAMP,

                UNIQUE(symbol, funding_time)
            )
        """)

        # Create tickers table (current prices)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS tickers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                symbol VARCHAR(20) NOT NULL,
                price DECIMAL(20, 8) NOT NULL,
                bid DECIMAL(20, 8),
                ask DECIMAL(20, 8),
                volume_24h DECIMAL(20, 8),
                quote_volume_24h DECIMAL(20, 8),
                price_change_24h DECIMAL(20, 8),
                price_change_pct_24h DECIMAL(10, 4),
                timestamp BIGINT NOT NULL,
                fetched_at DATETIME DEFAULT CURRENT_TIMESTAMP,

                UNIQUE(symbol, timestamp)
            )
        """)

        # Create mark prices table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS mark_prices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                symbol VARCHAR(20) NOT NULL,
                mark_price DECIMAL(20, 8) NOT NULL,
                index_price DECIMAL(20, 8),
                funding_rate DECIMAL(10, 8),
                next_funding_time BIGINT,
                timestamp BIGINT NOT NULL,
                fetched_at DATETIME DEFAULT CURRENT_TIMESTAMP,

                UNIQUE(symbol, timestamp)
            )
        """)

        # Create CoinAPI indexes table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS coinapi_indexes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                index_name VARCHAR(20) NOT NULL,
                value DECIMAL(20, 8) NOT NULL,
                timestamp DATETIME NOT NULL,
                time_coinapi VARCHAR(50),
                fetched_at DATETIME DEFAULT CURRENT_TIMESTAMP,

                UNIQUE(index_name, timestamp)
            )
        """)

        # Create economic releases table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS economic_releases (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                release_id INTEGER NOT NULL,
                release_name VARCHAR(100) NOT NULL,
                impact VARCHAR(20) NOT NULL,
                scheduled_time DATETIME NOT NULL,
                actual_value DECIMAL(20, 4),
                forecast_value DECIMAL(20, 4),
                previous_value DECIMAL(20, 4),
                description TEXT,
                fetched_at DATETIME DEFAULT CURRENT_TIMESTAMP,

                UNIQUE(release_id, scheduled_time)
            )
        """)

        # Create news events table (Haiku-flagged)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS news_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                news_item_id INTEGER NOT NULL,
                source VARCHAR(50) NOT NULL,
                title TEXT NOT NULL,
                url TEXT,
                published_at DATETIME NOT NULL,

                -- Haiku classification
                sentiment_score DECIMAL(4, 3),
                relevance_score DECIMAL(4, 3),
                urgency VARCHAR(20),
                affected_assets TEXT,
                one_line_summary TEXT,

                -- Escalation
                escalated BOOLEAN DEFAULT FALSE,
                escalation_reason TEXT,
                escalation_model VARCHAR(50),

                flagged_at DATETIME DEFAULT CURRENT_TIMESTAMP,

                UNIQUE(news_item_id)
            )
        """)

        # Create oracle predictions table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS oracle_predictions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                prediction_timestamp DATETIME NOT NULL,
                analysis_period_hours INTEGER NOT NULL,
                ai_model VARCHAR(20) NOT NULL,

                -- Predictions
                predicted_direction VARCHAR(20) NOT NULL,
                predicted_volatility VARCHAR(20) NOT NULL,
                regime_confidence DECIMAL(4, 3) NOT NULL,

                -- Market context at prediction time
                btc_price DECIMAL(20, 8),
                capivix_value DECIMAL(10, 4),
                funding_rate DECIMAL(10, 8),

                -- Actual outcomes (filled in after analysis_period_hours)
                actual_direction VARCHAR(20),
                actual_volatility VARCHAR(20),
                actual_price_change_pct DECIMAL(10, 4),
                actual_realized_vol DECIMAL(10, 4),

                -- Accuracy flags
                direction_correct BOOLEAN,
                volatility_correct BOOLEAN,
                confidence_vs_reality VARCHAR(20),

                -- Reflection metadata
                reflection_added_at DATETIME,
                what_went_well TEXT,
                what_to_improve TEXT,
                regime_changes TEXT,

                -- News impact
                news_escalations_count INTEGER DEFAULT 0,
                news_impact_summary TEXT,

                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,

                UNIQUE(prediction_timestamp, ai_model)
            )
        """)

        # Create indexes for performance
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_ohlcv_symbol_time
            ON ohlcv(symbol, timeframe, open_time DESC)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_funding_symbol_time
            ON funding_rates(symbol, funding_time DESC)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_tickers_symbol_time
            ON tickers(symbol, timestamp DESC)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_mark_symbol_time
            ON mark_prices(symbol, timestamp DESC)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_coinapi_index_time
            ON coinapi_indexes(index_name, timestamp DESC)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_econ_releases_time
            ON economic_releases(scheduled_time DESC)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_econ_releases_impact
            ON economic_releases(impact, scheduled_time DESC)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_news_events_time
            ON news_events(published_at DESC)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_news_events_urgency
            ON news_events(urgency, published_at DESC)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_oracle_predictions_time
            ON oracle_predictions(prediction_timestamp DESC)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_oracle_predictions_model
            ON oracle_predictions(ai_model, prediction_timestamp DESC)
        """)

        conn.commit()
        conn.close()

        logger.info(f"Market data database initialized: {self.db_path}")

    # ========================================
    # OHLCV STORAGE
    # ========================================

    def store_ohlcv(
        self,
        symbol: str,
        timeframe: str,
        candles: List[List]
    ) -> int:
        """
        Store OHLCV candlestick data.

        Args:
            symbol: Trading pair symbol (e.g., "BTCUSDT")
            timeframe: Timeframe (e.g., "5m", "1h", "1d")
            candles: List of candles in format:
                [open_time, open, high, low, close, volume, close_time, quote_volume, num_trades, ...]

        Returns:
            Number of candles stored (excludes duplicates)
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        stored_count = 0

        for candle in candles:
            try:
                # Extract candle data
                open_time = int(candle[0])
                open_price = float(candle[1])
                high = float(candle[2])
                low = float(candle[3])
                close = float(candle[4])
                volume = float(candle[5])
                close_time = int(candle[6])
                quote_volume = float(candle[7]) if len(candle) > 7 else None
                num_trades = int(candle[8]) if len(candle) > 8 else None

                # Insert with conflict resolution (ignore duplicates)
                cursor.execute("""
                    INSERT OR IGNORE INTO ohlcv (
                        symbol, timeframe, open_time, close_time,
                        open, high, low, close, volume,
                        quote_volume, num_trades
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    symbol, timeframe, open_time, close_time,
                    open_price, high, low, close, volume,
                    quote_volume, num_trades
                ))

                if cursor.rowcount > 0:
                    stored_count += 1

            except Exception as e:
                logger.warning(f"Error storing candle for {symbol} {timeframe}: {e}")
                continue

        conn.commit()
        conn.close()

        logger.info(f"Stored {stored_count}/{len(candles)} candles for {symbol} {timeframe}")
        return stored_count

    def get_ohlcv(
        self,
        symbol: str,
        timeframe: str,
        start_time: Optional[int] = None,
        end_time: Optional[int] = None,
        limit: int = 500
    ) -> List[Dict[str, Any]]:
        """
        Get OHLCV candlestick data from database.

        Args:
            symbol: Trading pair symbol
            timeframe: Timeframe
            start_time: Start timestamp in milliseconds (optional)
            end_time: End timestamp in milliseconds (optional)
            limit: Maximum number of candles (default 500)

        Returns:
            List of candles as dictionaries
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        query = """
            SELECT * FROM ohlcv
            WHERE symbol = ? AND timeframe = ?
        """
        params = [symbol, timeframe]

        if start_time:
            query += " AND open_time >= ?"
            params.append(start_time)

        if end_time:
            query += " AND open_time <= ?"
            params.append(end_time)

        query += " ORDER BY open_time DESC LIMIT ?"
        params.append(limit)

        cursor.execute(query, params)
        rows = cursor.fetchall()

        candles = [dict(row) for row in rows]
        conn.close()

        return candles

    # ========================================
    # FUNDING RATE STORAGE
    # ========================================

    def store_funding_rates(
        self,
        symbol: str,
        funding_data: List[Dict[str, Any]]
    ) -> int:
        """
        Store funding rate data.

        Args:
            symbol: Trading pair symbol
            funding_data: List of funding rate entries with keys:
                - fundingTime: timestamp in ms
                - fundingRate: funding rate value
                - markPrice: mark price (optional)

        Returns:
            Number of entries stored (excludes duplicates)
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        stored_count = 0

        for entry in funding_data:
            try:
                funding_time = int(entry.get('fundingTime', 0))
                funding_rate = float(entry.get('fundingRate', 0))
                mark_price = float(entry.get('markPrice')) if 'markPrice' in entry else None

                # Insert with conflict resolution
                cursor.execute("""
                    INSERT OR IGNORE INTO funding_rates (
                        symbol, funding_time, funding_rate, mark_price
                    ) VALUES (?, ?, ?, ?)
                """, (symbol, funding_time, funding_rate, mark_price))

                if cursor.rowcount > 0:
                    stored_count += 1

            except Exception as e:
                logger.warning(f"Error storing funding rate for {symbol}: {e}")
                continue

        conn.commit()
        conn.close()

        logger.info(f"Stored {stored_count}/{len(funding_data)} funding rates for {symbol}")
        return stored_count

    def get_funding_rates(
        self,
        symbol: str,
        start_time: Optional[int] = None,
        end_time: Optional[int] = None,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """
        Get funding rate data from database.

        Args:
            symbol: Trading pair symbol
            start_time: Start timestamp in milliseconds (optional)
            end_time: End timestamp in milliseconds (optional)
            limit: Maximum number of entries (default 100)

        Returns:
            List of funding rate entries as dictionaries
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        query = """
            SELECT * FROM funding_rates
            WHERE symbol = ?
        """
        params = [symbol]

        if start_time:
            query += " AND funding_time >= ?"
            params.append(start_time)

        if end_time:
            query += " AND funding_time <= ?"
            params.append(end_time)

        query += " ORDER BY funding_time DESC LIMIT ?"
        params.append(limit)

        cursor.execute(query, params)
        rows = cursor.fetchall()

        rates = [dict(row) for row in rows]
        conn.close()

        return rates

    # ========================================
    # TICKER STORAGE
    # ========================================

    def store_ticker(
        self,
        symbol: str,
        ticker_data: Dict[str, Any]
    ) -> bool:
        """
        Store ticker (current price) data.

        Args:
            symbol: Trading pair symbol
            ticker_data: Ticker data with keys:
                - price: current price
                - bid, ask: bid/ask prices (optional)
                - volume_24h, quote_volume_24h (optional)
                - price_change_24h, price_change_pct_24h (optional)
                - timestamp: timestamp in ms

        Returns:
            True if stored successfully
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        try:
            timestamp = int(ticker_data.get('timestamp', datetime.utcnow().timestamp() * 1000))
            price = float(ticker_data.get('price', 0))
            bid = float(ticker_data['bid']) if 'bid' in ticker_data else None
            ask = float(ticker_data['ask']) if 'ask' in ticker_data else None
            volume_24h = float(ticker_data['volume_24h']) if 'volume_24h' in ticker_data else None
            quote_volume_24h = float(ticker_data['quote_volume_24h']) if 'quote_volume_24h' in ticker_data else None
            price_change_24h = float(ticker_data['price_change_24h']) if 'price_change_24h' in ticker_data else None
            price_change_pct_24h = float(ticker_data['price_change_pct_24h']) if 'price_change_pct_24h' in ticker_data else None

            cursor.execute("""
                INSERT OR IGNORE INTO tickers (
                    symbol, price, bid, ask, volume_24h, quote_volume_24h,
                    price_change_24h, price_change_pct_24h, timestamp
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                symbol, price, bid, ask, volume_24h, quote_volume_24h,
                price_change_24h, price_change_pct_24h, timestamp
            ))

            conn.commit()
            success = cursor.rowcount > 0

            if success:
                logger.debug(f"Stored ticker for {symbol}: ${price:,.2f}")

            return success

        except Exception as e:
            logger.error(f"Error storing ticker for {symbol}: {e}")
            return False

        finally:
            conn.close()

    # ========================================
    # MARK PRICE STORAGE
    # ========================================

    def store_mark_price(
        self,
        symbol: str,
        mark_data: Dict[str, Any]
    ) -> bool:
        """
        Store mark price data.

        Args:
            symbol: Trading pair symbol
            mark_data: Mark price data with keys:
                - markPrice: mark price
                - indexPrice: index price (optional)
                - fundingRate: funding rate (optional)
                - nextFundingTime: next funding time in ms (optional)
                - timestamp: timestamp in ms

        Returns:
            True if stored successfully
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        try:
            timestamp = int(mark_data.get('timestamp', datetime.utcnow().timestamp() * 1000))
            mark_price = float(mark_data.get('markPrice', 0))
            index_price = float(mark_data['indexPrice']) if 'indexPrice' in mark_data else None
            funding_rate = float(mark_data['fundingRate']) if 'fundingRate' in mark_data else None
            next_funding_time = int(mark_data['nextFundingTime']) if 'nextFundingTime' in mark_data else None

            cursor.execute("""
                INSERT OR IGNORE INTO mark_prices (
                    symbol, mark_price, index_price, funding_rate,
                    next_funding_time, timestamp
                ) VALUES (?, ?, ?, ?, ?, ?)
            """, (
                symbol, mark_price, index_price, funding_rate,
                next_funding_time, timestamp
            ))

            conn.commit()
            success = cursor.rowcount > 0

            if success:
                logger.debug(f"Stored mark price for {symbol}: ${mark_price:,.2f}")

            return success

        except Exception as e:
            logger.error(f"Error storing mark price for {symbol}: {e}")
            return False

        finally:
            conn.close()

    # ========================================
    # UTILITY METHODS
    # ========================================

    def get_database_stats(self) -> Dict[str, Any]:
        """
        Get database statistics.

        Returns:
            Dictionary with stats for all tables
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        stats = {}

        # OHLCV stats
        cursor.execute("SELECT COUNT(*) FROM ohlcv")
        stats['ohlcv_total'] = cursor.fetchone()[0]

        cursor.execute("""
            SELECT symbol, timeframe, COUNT(*) as count
            FROM ohlcv
            GROUP BY symbol, timeframe
        """)
        stats['ohlcv_breakdown'] = [
            {"symbol": row[0], "timeframe": row[1], "count": row[2]}
            for row in cursor.fetchall()
        ]

        # Funding rates stats
        cursor.execute("SELECT COUNT(*) FROM funding_rates")
        stats['funding_rates_total'] = cursor.fetchone()[0]

        cursor.execute("""
            SELECT symbol, COUNT(*) as count
            FROM funding_rates
            GROUP BY symbol
        """)
        stats['funding_rates_breakdown'] = {
            row[0]: row[1] for row in cursor.fetchall()
        }

        # Tickers stats
        cursor.execute("SELECT COUNT(*) FROM tickers")
        stats['tickers_total'] = cursor.fetchone()[0]

        # Mark prices stats
        cursor.execute("SELECT COUNT(*) FROM mark_prices")
        stats['mark_prices_total'] = cursor.fetchone()[0]

        # CoinAPI indexes stats
        cursor.execute("SELECT COUNT(*) FROM coinapi_indexes")
        stats['coinapi_indexes_total'] = cursor.fetchone()[0]

        cursor.execute("""
            SELECT index_name, COUNT(*) as count
            FROM coinapi_indexes
            GROUP BY index_name
        """)
        stats['coinapi_indexes_breakdown'] = {
            row[0]: row[1] for row in cursor.fetchall()
        }

        # Economic releases stats
        cursor.execute("SELECT COUNT(*) FROM economic_releases")
        stats['economic_releases_total'] = cursor.fetchone()[0]

        cursor.execute("""
            SELECT impact, COUNT(*) as count
            FROM economic_releases
            GROUP BY impact
        """)
        stats['economic_releases_breakdown'] = {
            row[0]: row[1] for row in cursor.fetchall()
        }

        # News events stats
        cursor.execute("SELECT COUNT(*) FROM news_events")
        stats['news_events_total'] = cursor.fetchone()[0]

        cursor.execute("""
            SELECT urgency, COUNT(*) as count
            FROM news_events
            GROUP BY urgency
        """)
        stats['news_events_breakdown'] = {
            row[0]: row[1] for row in cursor.fetchall()
        }

        # Oracle predictions stats
        cursor.execute("SELECT COUNT(*) FROM oracle_predictions")
        stats['oracle_predictions_total'] = cursor.fetchone()[0]

        cursor.execute("""
            SELECT ai_model, COUNT(*) as count
            FROM oracle_predictions
            GROUP BY ai_model
        """)
        stats['oracle_predictions_by_model'] = {
            row[0]: row[1] for row in cursor.fetchall()
        }

        cursor.execute("""
            SELECT COUNT(*) FROM oracle_predictions
            WHERE actual_direction IS NOT NULL
        """)
        stats['oracle_predictions_with_outcomes'] = cursor.fetchone()[0]

        conn.close()
        return stats

    def get_latest_candle(
        self,
        symbol: str,
        timeframe: str
    ) -> Optional[Dict[str, Any]]:
        """
        Get the most recent candle for a symbol and timeframe.

        Args:
            symbol: Trading pair symbol
            timeframe: Timeframe

        Returns:
            Latest candle as dictionary, or None if not found
        """
        candles = self.get_ohlcv(symbol, timeframe, limit=1)
        return candles[0] if candles else None

    def clear_old_data(
        self,
        days_to_keep: int = 30
    ) -> Dict[str, int]:
        """
        Clear data older than specified days.

        Args:
            days_to_keep: Number of days to keep (default 30)

        Returns:
            Dictionary with counts of deleted rows per table
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Calculate cutoff timestamp
        cutoff_dt = datetime.utcnow() - timedelta(days=days_to_keep)
        cutoff_ms = int(cutoff_dt.timestamp() * 1000)

        deleted = {}

        # Delete old OHLCV data
        cursor.execute("DELETE FROM ohlcv WHERE open_time < ?", (cutoff_ms,))
        deleted['ohlcv'] = cursor.rowcount

        # Delete old funding rates
        cursor.execute("DELETE FROM funding_rates WHERE funding_time < ?", (cutoff_ms,))
        deleted['funding_rates'] = cursor.rowcount

        # Delete old tickers
        cursor.execute("DELETE FROM tickers WHERE timestamp < ?", (cutoff_ms,))
        deleted['tickers'] = cursor.rowcount

        # Delete old mark prices
        cursor.execute("DELETE FROM mark_prices WHERE timestamp < ?", (cutoff_ms,))
        deleted['mark_prices'] = cursor.rowcount

        conn.commit()
        conn.close()

        logger.info(f"Cleared old data: {deleted}")
        return deleted

    # ========================================
    # COINAPI INDEXES STORAGE
    # ========================================

    def store_coinapi_index(
        self,
        index_name: str,
        value: float,
        time_coinapi: Optional[str] = None
    ) -> bool:
        """
        Store CoinAPI index value (CAPIVIX, VWAP, PRIMKT).

        Args:
            index_name: Index name (e.g., "CAPIVIX", "VWAP", "PRIMKT")
            value: Index value
            time_coinapi: Timestamp from CoinAPI (optional, uses current time if not provided)

        Returns:
            True if stored successfully
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        try:
            # Parse timestamp
            if time_coinapi:
                timestamp = datetime.fromisoformat(time_coinapi.replace('Z', '+00:00'))
            else:
                timestamp = datetime.now()

            cursor.execute("""
                INSERT OR IGNORE INTO coinapi_indexes (
                    index_name, value, timestamp, time_coinapi
                ) VALUES (?, ?, ?, ?)
            """, (index_name, value, timestamp.isoformat(), time_coinapi))

            conn.commit()
            success = cursor.rowcount > 0

            if success:
                logger.debug(f"Stored {index_name}: {value:.2f}")

            return success

        except Exception as e:
            logger.error(f"Error storing CoinAPI index {index_name}: {e}")
            return False

        finally:
            conn.close()

    def get_coinapi_indexes(
        self,
        index_name: Optional[str] = None,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """
        Get CoinAPI index history.

        Args:
            index_name: Specific index to fetch (optional, fetches all if None)
            limit: Maximum number of entries (default 100)

        Returns:
            List of index entries
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        if index_name:
            cursor.execute("""
                SELECT * FROM coinapi_indexes
                WHERE index_name = ?
                ORDER BY timestamp DESC
                LIMIT ?
            """, (index_name, limit))
        else:
            cursor.execute("""
                SELECT * FROM coinapi_indexes
                ORDER BY timestamp DESC
                LIMIT ?
            """, (limit,))

        rows = cursor.fetchall()
        indexes = [dict(row) for row in rows]
        conn.close()

        return indexes

    def get_latest_coinapi_indexes(self) -> Dict[str, float]:
        """
        Get latest values for all CoinAPI indexes.

        Returns:
            Dictionary with index_name: value
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            SELECT DISTINCT index_name FROM coinapi_indexes
        """)
        index_names = [row[0] for row in cursor.fetchall()]

        latest_values = {}
        for index_name in index_names:
            cursor.execute("""
                SELECT value FROM coinapi_indexes
                WHERE index_name = ?
                ORDER BY timestamp DESC
                LIMIT 1
            """, (index_name,))

            result = cursor.fetchone()
            if result:
                latest_values[index_name] = float(result[0])

        conn.close()
        return latest_values

    # ========================================
    # ECONOMIC RELEASES STORAGE
    # ========================================

    def store_economic_release(
        self,
        release_id: int,
        release_name: str,
        impact: str,
        scheduled_time: datetime,
        actual_value: Optional[float] = None,
        forecast_value: Optional[float] = None,
        previous_value: Optional[float] = None,
        description: Optional[str] = None
    ) -> bool:
        """
        Store HIGH/EXTREME impact economic release.

        Args:
            release_id: FRED release ID
            release_name: Release name (e.g., "NFP", "CPI")
            impact: Impact level (HIGH or EXTREME)
            scheduled_time: Scheduled release time
            actual_value: Actual value (if released)
            forecast_value: Forecast/estimate value
            previous_value: Previous value
            description: Release description

        Returns:
            True if stored successfully
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        try:
            cursor.execute("""
                INSERT OR REPLACE INTO economic_releases (
                    release_id, release_name, impact, scheduled_time,
                    actual_value, forecast_value, previous_value, description
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                release_id, release_name, impact, scheduled_time.isoformat(),
                actual_value, forecast_value, previous_value, description
            ))

            conn.commit()
            success = cursor.rowcount > 0

            if success:
                logger.info(f"Stored economic release: {release_name} ({impact})")

            return success

        except Exception as e:
            logger.error(f"Error storing economic release {release_name}: {e}")
            return False

        finally:
            conn.close()

    def get_economic_releases(
        self,
        impact: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """
        Get economic releases.

        Args:
            impact: Filter by impact (HIGH or EXTREME)
            start_time: Start time filter
            end_time: End time filter
            limit: Maximum number of entries

        Returns:
            List of economic release entries
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        query = "SELECT * FROM economic_releases WHERE 1=1"
        params = []

        if impact:
            query += " AND impact = ?"
            params.append(impact)

        if start_time:
            query += " AND scheduled_time >= ?"
            params.append(start_time.isoformat())

        if end_time:
            query += " AND scheduled_time <= ?"
            params.append(end_time.isoformat())

        query += " ORDER BY scheduled_time DESC LIMIT ?"
        params.append(limit)

        cursor.execute(query, params)
        rows = cursor.fetchall()

        releases = [dict(row) for row in rows]
        conn.close()

        return releases

    # ========================================
    # NEWS EVENTS STORAGE (Haiku-flagged)
    # ========================================

    def store_news_event(
        self,
        news_item_id: int,
        source: str,
        title: str,
        url: str,
        published_at: datetime,
        sentiment_score: float,
        relevance_score: float,
        urgency: str,
        affected_assets: List[str],
        one_line_summary: str,
        escalated: bool = False,
        escalation_reason: Optional[str] = None,
        escalation_model: Optional[str] = None
    ) -> bool:
        """
        Store Haiku-flagged news event.

        Args:
            news_item_id: Reference to news_items table
            source: News source
            title: News title
            url: News URL
            published_at: Published datetime
            sentiment_score: Haiku sentiment (-1.0 to 1.0)
            relevance_score: Haiku relevance (0.0 to 1.0)
            urgency: Urgency level (LOW/MEDIUM/HIGH/BREAKING)
            affected_assets: List of affected asset symbols
            one_line_summary: One-line summary from Haiku
            escalated: Whether escalated to Sonnet
            escalation_reason: Reason for escalation
            escalation_model: Model used for escalation

        Returns:
            True if stored successfully
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        try:
            cursor.execute("""
                INSERT OR IGNORE INTO news_events (
                    news_item_id, source, title, url, published_at,
                    sentiment_score, relevance_score, urgency,
                    affected_assets, one_line_summary,
                    escalated, escalation_reason, escalation_model
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                news_item_id, source, title, url, published_at.isoformat(),
                sentiment_score, relevance_score, urgency,
                json.dumps(affected_assets), one_line_summary,
                escalated, escalation_reason, escalation_model
            ))

            conn.commit()
            success = cursor.rowcount > 0

            if success:
                logger.info(f"Stored news event: {title[:50]}... (urgency: {urgency})")

            return success

        except Exception as e:
            logger.error(f"Error storing news event: {e}")
            return False

        finally:
            conn.close()

    def get_news_events(
        self,
        urgency: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """
        Get Haiku-flagged news events.

        Args:
            urgency: Filter by urgency (LOW/MEDIUM/HIGH/BREAKING)
            start_time: Start time filter
            end_time: End time filter
            limit: Maximum number of entries

        Returns:
            List of news event entries
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        query = "SELECT * FROM news_events WHERE 1=1"
        params = []

        if urgency:
            query += " AND urgency = ?"
            params.append(urgency)

        if start_time:
            query += " AND published_at >= ?"
            params.append(start_time.isoformat())

        if end_time:
            query += " AND published_at <= ?"
            params.append(end_time.isoformat())

        query += " ORDER BY published_at DESC LIMIT ?"
        params.append(limit)

        cursor.execute(query, params)
        rows = cursor.fetchall()

        events = [dict(row) for row in rows]
        conn.close()

        return events

    # ========================================
    # ORACLE PREDICTIONS STORAGE
    # ========================================

    def store_oracle_prediction(
        self,
        prediction_timestamp: datetime,
        ai_model: str,
        analysis_period_hours: int,
        predicted_direction: str,
        predicted_volatility: str,
        regime_confidence: float,
        btc_price: Optional[float] = None,
        capivix_value: Optional[float] = None,
        funding_rate: Optional[float] = None
    ) -> bool:
        """
        Store initial oracle prediction (before outcomes known).

        Args:
            prediction_timestamp: When prediction was made
            ai_model: AI model (opus/sonnet/haiku)
            analysis_period_hours: Hours until next reflection
            predicted_direction: BULLISH/BEARISH/RANGEBOUND
            predicted_volatility: LOW/MED/HIGH/EXTREME
            regime_confidence: Confidence level (0.0-1.0)
            btc_price: BTC price at prediction time
            capivix_value: CAPIVIX value at prediction time
            funding_rate: Funding rate at prediction time

        Returns:
            True if stored successfully
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        try:
            cursor.execute("""
                INSERT OR IGNORE INTO oracle_predictions (
                    prediction_timestamp, ai_model, analysis_period_hours,
                    predicted_direction, predicted_volatility, regime_confidence,
                    btc_price, capivix_value, funding_rate
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                prediction_timestamp.isoformat(), ai_model, analysis_period_hours,
                predicted_direction, predicted_volatility, regime_confidence,
                btc_price, capivix_value, funding_rate
            ))

            conn.commit()
            logger.info(f"Stored oracle prediction from {ai_model}: {predicted_direction}/{predicted_volatility}")
            return True

        except Exception as e:
            logger.error(f"Error storing oracle prediction: {e}")
            return False

        finally:
            conn.close()

    def update_oracle_outcome(
        self,
        prediction_timestamp: datetime,
        ai_model: str,
        actual_direction: str,
        actual_volatility: str,
        actual_price_change_pct: float,
        actual_realized_vol: float,
        direction_correct: bool,
        volatility_correct: bool,
        confidence_vs_reality: str,
        news_escalations_count: int = 0,
        news_impact_summary: Optional[str] = None,
        what_went_well: Optional[str] = None,
        what_to_improve: Optional[str] = None,
        regime_changes: Optional[List[str]] = None
    ) -> bool:
        """
        Update oracle prediction with actual outcomes (after analysis period).

        Args:
            prediction_timestamp: Original prediction timestamp
            ai_model: AI model
            actual_direction: Actual market direction
            actual_volatility: Actual volatility level
            actual_price_change_pct: Actual price change %
            actual_realized_vol: Actual realized volatility
            direction_correct: Was direction prediction correct?
            volatility_correct: Was volatility prediction correct?
            confidence_vs_reality: overconfident/calibrated/underconfident
            news_escalations_count: Number of news escalations during period
            news_impact_summary: Summary of news impact
            what_went_well: Reflection on successes
            what_to_improve: Reflection on areas to improve
            regime_changes: List of regime changes during period

        Returns:
            True if updated successfully
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        try:
            regime_changes_json = json.dumps(regime_changes) if regime_changes else None

            cursor.execute("""
                UPDATE oracle_predictions
                SET actual_direction = ?,
                    actual_volatility = ?,
                    actual_price_change_pct = ?,
                    actual_realized_vol = ?,
                    direction_correct = ?,
                    volatility_correct = ?,
                    confidence_vs_reality = ?,
                    news_escalations_count = ?,
                    news_impact_summary = ?,
                    what_went_well = ?,
                    what_to_improve = ?,
                    regime_changes = ?,
                    reflection_added_at = ?
                WHERE prediction_timestamp = ? AND ai_model = ?
            """, (
                actual_direction, actual_volatility,
                actual_price_change_pct, actual_realized_vol,
                direction_correct, volatility_correct,
                confidence_vs_reality,
                news_escalations_count, news_impact_summary,
                what_went_well, what_to_improve, regime_changes_json,
                datetime.now().isoformat(),
                prediction_timestamp.isoformat(), ai_model
            ))

            conn.commit()
            logger.info(f"Updated oracle outcome for {ai_model} at {prediction_timestamp}")
            return True

        except Exception as e:
            logger.error(f"Error updating oracle outcome: {e}")
            return False

        finally:
            conn.close()

    def get_oracle_predictions(
        self,
        ai_model: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        only_with_outcomes: bool = False,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """
        Get oracle predictions with optional filtering.

        Args:
            ai_model: Filter by AI model
            start_time: Start time filter
            end_time: End time filter
            only_with_outcomes: Only return predictions with outcomes filled
            limit: Maximum number of entries

        Returns:
            List of prediction entries
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        query = "SELECT * FROM oracle_predictions WHERE 1=1"
        params = []

        if ai_model:
            query += " AND ai_model = ?"
            params.append(ai_model)

        if start_time:
            query += " AND prediction_timestamp >= ?"
            params.append(start_time.isoformat())

        if end_time:
            query += " AND prediction_timestamp <= ?"
            params.append(end_time.isoformat())

        if only_with_outcomes:
            query += " AND actual_direction IS NOT NULL"

        query += " ORDER BY prediction_timestamp DESC LIMIT ?"
        params.append(limit)

        cursor.execute(query, params)
        rows = cursor.fetchall()

        predictions = [dict(row) for row in rows]
        conn.close()

        return predictions

    def get_oracle_accuracy_stats(
        self,
        ai_model: str = "opus",
        days: int = 20
    ) -> Dict[str, Any]:
        """
        Calculate oracle accuracy statistics over time period.

        Args:
            ai_model: AI model to analyze
            days: Number of days to analyze

        Returns:
            Dictionary with accuracy statistics
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cutoff = datetime.now() - timedelta(days=days)

        # Get all predictions with outcomes
        cursor.execute("""
            SELECT
                predicted_direction,
                actual_direction,
                predicted_volatility,
                actual_volatility,
                direction_correct,
                volatility_correct,
                regime_confidence,
                confidence_vs_reality,
                actual_price_change_pct,
                news_escalations_count
            FROM oracle_predictions
            WHERE ai_model = ?
              AND prediction_timestamp >= ?
              AND actual_direction IS NOT NULL
            ORDER BY prediction_timestamp DESC
        """, (ai_model, cutoff.isoformat()))

        rows = cursor.fetchall()
        conn.close()

        if not rows:
            return {
                "ai_model": ai_model,
                "period_days": days,
                "total_predictions": 0,
                "direction_accuracy": 0.0,
                "volatility_accuracy": 0.0,
                "overall_accuracy": 0.0
            }

        total = len(rows)
        direction_correct = sum(1 for r in rows if r[4])  # direction_correct column
        volatility_correct = sum(1 for r in rows if r[5])  # volatility_correct column
        both_correct = sum(1 for r in rows if r[4] and r[5])

        # Confidence calibration
        overconfident = sum(1 for r in rows if r[7] == "overconfident")
        calibrated = sum(1 for r in rows if r[7] == "calibrated")
        underconfident = sum(1 for r in rows if r[7] == "underconfident")

        # Average metrics
        avg_confidence = sum(r[6] for r in rows if r[6] is not None) / total if total > 0 else 0
        avg_price_change = sum(abs(r[8]) for r in rows if r[8] is not None) / total if total > 0 else 0

        # News impact
        predictions_with_news = sum(1 for r in rows if r[9] > 0)

        return {
            "ai_model": ai_model,
            "period_days": days,
            "total_predictions": total,
            "direction_accuracy": direction_correct / total,
            "volatility_accuracy": volatility_correct / total,
            "overall_accuracy": both_correct / total,
            "confidence_calibration": {
                "overconfident": overconfident,
                "calibrated": calibrated,
                "underconfident": underconfident
            },
            "avg_confidence": avg_confidence,
            "avg_abs_price_change": avg_price_change,
            "predictions_with_news_impact": predictions_with_news
        }
