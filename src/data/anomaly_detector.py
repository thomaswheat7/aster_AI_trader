"""
Anomaly Detector - Statistical anomaly detection for crypto market data.

Runs rule-based calculations to detect anomalies:
- Price spikes (>3% in 5min)
- Volume spikes (>2x 20-period average)
- Funding rate extremes (>2SD from weekly average)
- Whale trades (>$500k single trade)

Only detected anomalies are sent to Haiku for AI analysis.
"""

import asyncio
import asyncpg
import json
import logging
from datetime import datetime, timezone, timedelta
from typing import List, Dict, Any, Optional
from pathlib import Path

logger = logging.getLogger(__name__)


class AnomalyDetector:
    """Detects market anomalies using statistical rules."""

    def __init__(self, db_config: Dict[str, Any], config_path: Optional[str] = None):
        """
        Initialize anomaly detector.

        Args:
            db_config: PostgreSQL connection config
            config_path: Path to anomaly_thresholds.json (optional)
        """
        self.db_config = db_config
        self.pool: Optional[asyncpg.Pool] = None

        # Load thresholds from config file
        if config_path is None:
            config_path = Path(__file__).parent.parent.parent / 'config' / 'anomaly_thresholds.json'

        self.thresholds = self._load_thresholds(config_path)

    def _load_thresholds(self, config_path: Path) -> Dict[str, Any]:
        """Load anomaly thresholds from config file."""
        try:
            with open(config_path, 'r') as f:
                config = json.load(f)
                return config
        except FileNotFoundError:
            logger.warning(f"Config file not found: {config_path}, using defaults")
            return {
                "default": {
                    "price_spike_pct": 3.0,
                    "volume_spike_multiplier": 2.0,
                    "funding_rate_stddev": 2.0,
                    "funding_lookback_days": 7,
                    "whale_trade_usd": 500000
                },
                "per_symbol": {}
            }

    def _get_threshold(self, symbol: str, key: str) -> float:
        """Get threshold for specific symbol, falling back to default."""
        # Check symbol-specific threshold
        if symbol in self.thresholds.get('per_symbol', {}):
            if key in self.thresholds['per_symbol'][symbol]:
                return self.thresholds['per_symbol'][symbol][key]

        # Fall back to default
        return self.thresholds['default'][key]

    async def connect(self):
        """Establish database connection pool."""
        self.pool = await asyncpg.create_pool(
            host=self.db_config['host'],
            port=self.db_config['port'],
            user=self.db_config['user'],
            password=self.db_config['password'],
            database=self.db_config['database'],
            min_size=2,
            max_size=5
        )
        logger.info("Anomaly detector connected to database")

    async def close(self):
        """Close database connection pool."""
        if self.pool:
            await self.pool.close()
            logger.info("Anomaly detector disconnected from database")

    async def detect_all(self, lookback_minutes: int = 5) -> List[Dict[str, Any]]:
        """
        Run all anomaly checks and return detected anomalies.

        Args:
            lookback_minutes: How many minutes of recent data to check

        Returns:
            List of detected anomalies with type, symbol, severity, details
        """
        if not self.pool:
            await self.connect()

        anomalies = []

        # Run all detection methods
        try:
            price_anomalies = await self._check_price_spikes(lookback_minutes)
            anomalies.extend(price_anomalies)

            volume_anomalies = await self._check_volume_spikes(lookback_minutes)
            anomalies.extend(volume_anomalies)

            funding_anomalies = await self._check_funding_extremes(lookback_minutes)
            anomalies.extend(funding_anomalies)

            whale_anomalies = await self._check_whale_trades(lookback_minutes)
            anomalies.extend(whale_anomalies)

            # Log all detected anomalies to database
            if anomalies:
                await self._log_anomalies(anomalies)
                logger.info(f"Detected {len(anomalies)} anomalies: {[a['type'] for a in anomalies]}")
            else:
                logger.debug("No anomalies detected")

        except Exception as e:
            logger.error(f"Error during anomaly detection: {e}", exc_info=True)

        return anomalies

    async def _check_price_spikes(self, lookback_minutes: int) -> List[Dict[str, Any]]:
        """
        Detect price spikes >3% in lookback window.

        Uses 1-minute candles to detect rapid price movements.
        """
        query = """
            WITH recent_candles AS (
                SELECT
                    symbol,
                    timestamp,
                    close,
                    LAG(close, 1) OVER (PARTITION BY symbol ORDER BY timestamp) as prev_close
                FROM raw.ohlcv_1m
                WHERE timestamp > NOW() - INTERVAL '%s minutes'
                    AND timestamp <= NOW()
                ORDER BY symbol, timestamp DESC
            )
            SELECT
                symbol,
                timestamp,
                close,
                prev_close,
                ((close - prev_close) / NULLIF(prev_close, 0) * 100) as pct_change
            FROM recent_candles
            WHERE prev_close IS NOT NULL
                AND ABS((close - prev_close) / NULLIF(prev_close, 0) * 100) > $1
            ORDER BY timestamp DESC;
        """

        anomalies = []

        async with self.pool.acquire() as conn:
            # Check each symbol with its specific threshold
            for symbol in ['BTC', 'ETH', 'SOL', 'HYPE', 'ZEC']:
                threshold = self._get_threshold(symbol, 'price_spike_pct')

                rows = await conn.fetch(query % lookback_minutes, threshold)

                for row in rows:
                    pct_change = float(row['pct_change'])

                    # Determine severity based on magnitude
                    if abs(pct_change) > 10:
                        severity = 'CRITICAL'
                    elif abs(pct_change) > 5:
                        severity = 'HIGH'
                    else:
                        severity = 'MEDIUM'

                    anomalies.append({
                        'type': 'PRICE_SPIKE',
                        'symbol': row['symbol'],
                        'timestamp': row['timestamp'],
                        'severity': severity,
                        'details': {
                            'pct_change': round(pct_change, 2),
                            'price': float(row['close']),
                            'prev_price': float(row['prev_close']),
                            'direction': 'UP' if pct_change > 0 else 'DOWN'
                        }
                    })

        return anomalies

    async def _check_volume_spikes(self, lookback_minutes: int) -> List[Dict[str, Any]]:
        """
        Detect volume spikes >2x the 20-period average.

        Compares current 5-min volume to rolling 20-candle average.
        """
        query = """
            WITH volume_stats AS (
                SELECT
                    symbol,
                    timestamp,
                    volume,
                    AVG(volume) OVER (
                        PARTITION BY symbol
                        ORDER BY timestamp
                        ROWS BETWEEN 20 PRECEDING AND 1 PRECEDING
                    ) as avg_volume_20
                FROM raw.ohlcv_1m
                WHERE timestamp > NOW() - INTERVAL '%s minutes' - INTERVAL '20 minutes'
                    AND timestamp <= NOW()
            )
            SELECT
                symbol,
                timestamp,
                volume,
                avg_volume_20,
                (volume / NULLIF(avg_volume_20, 0)) as volume_ratio
            FROM volume_stats
            WHERE timestamp > NOW() - INTERVAL '%s minutes'
                AND avg_volume_20 IS NOT NULL
                AND volume > avg_volume_20 * $1
            ORDER BY timestamp DESC;
        """

        anomalies = []

        async with self.pool.acquire() as conn:
            for symbol in ['BTC', 'ETH', 'SOL', 'HYPE', 'ZEC']:
                threshold = self._get_threshold(symbol, 'volume_spike_multiplier')

                rows = await conn.fetch(query % (lookback_minutes, lookback_minutes), threshold)

                for row in rows:
                    volume_ratio = float(row['volume_ratio'])

                    # Determine severity
                    if volume_ratio > 5:
                        severity = 'CRITICAL'
                    elif volume_ratio > 3:
                        severity = 'HIGH'
                    else:
                        severity = 'MEDIUM'

                    anomalies.append({
                        'type': 'VOLUME_SPIKE',
                        'symbol': row['symbol'],
                        'timestamp': row['timestamp'],
                        'severity': severity,
                        'details': {
                            'volume': float(row['volume']),
                            'avg_volume_20': float(row['avg_volume_20']),
                            'volume_ratio': round(volume_ratio, 2)
                        }
                    })

        return anomalies

    async def _check_funding_extremes(self, lookback_minutes: int) -> List[Dict[str, Any]]:
        """
        Detect funding rate extremes using adaptive thresholds.

        Flags funding rates >2 standard deviations from weekly average.
        This accounts for coin-specific funding patterns.
        """
        lookback_days = self._get_threshold('BTC', 'funding_lookback_days')  # Use default
        stddev_threshold = self._get_threshold('BTC', 'funding_rate_stddev')

        query = """
            WITH funding_stats AS (
                SELECT
                    symbol,
                    timestamp,
                    funding_rate,
                    AVG(funding_rate) OVER (
                        PARTITION BY symbol
                        ORDER BY timestamp
                        RANGE BETWEEN INTERVAL '%s days' PRECEDING AND CURRENT ROW
                    ) as avg_funding,
                    STDDEV(funding_rate) OVER (
                        PARTITION BY symbol
                        ORDER BY timestamp
                        RANGE BETWEEN INTERVAL '%s days' PRECEDING AND CURRENT ROW
                    ) as stddev_funding
                FROM raw.asset_context
                WHERE timestamp > NOW() - INTERVAL '%s days'
                    AND funding_rate IS NOT NULL
            )
            SELECT
                symbol,
                timestamp,
                funding_rate,
                avg_funding,
                stddev_funding,
                ABS(funding_rate - avg_funding) / NULLIF(stddev_funding, 0) as z_score
            FROM funding_stats
            WHERE timestamp > NOW() - INTERVAL '%s minutes'
                AND stddev_funding > 0
                AND ABS(funding_rate - avg_funding) > stddev_funding * $1
            ORDER BY timestamp DESC;
        """

        anomalies = []

        async with self.pool.acquire() as conn:
            rows = await conn.fetch(
                query % (lookback_days, lookback_days, lookback_days, lookback_minutes),
                stddev_threshold
            )

            for row in rows:
                z_score = float(row['z_score']) if row['z_score'] else 0
                funding_rate = float(row['funding_rate'])

                # Determine severity based on z-score
                if z_score > 4:
                    severity = 'CRITICAL'
                elif z_score > 3:
                    severity = 'HIGH'
                else:
                    severity = 'MEDIUM'

                anomalies.append({
                    'type': 'FUNDING_EXTREME',
                    'symbol': row['symbol'],
                    'timestamp': row['timestamp'],
                    'severity': severity,
                    'details': {
                        'funding_rate': round(funding_rate * 100, 4),  # Convert to percentage
                        'avg_funding': round(float(row['avg_funding']) * 100, 4),
                        'stddev_funding': round(float(row['stddev_funding']) * 100, 4),
                        'z_score': round(z_score, 2),
                        'direction': 'POSITIVE' if funding_rate > row['avg_funding'] else 'NEGATIVE'
                    }
                })

        return anomalies

    async def _check_whale_trades(self, lookback_minutes: int) -> List[Dict[str, Any]]:
        """
        Detect whale trades >$500k USD.

        Identifies unusually large individual trades that may signal major market participants.
        """
        anomalies = []

        async with self.pool.acquire() as conn:
            for symbol in ['BTC', 'ETH', 'SOL', 'HYPE', 'ZEC']:
                threshold_usd = self._get_threshold(symbol, 'whale_trade_usd')

                query = """
                    SELECT
                        symbol,
                        timestamp,
                        price,
                        size,
                        side,
                        (price * size) as usd_value
                    FROM raw.trades
                    WHERE symbol = $1
                        AND timestamp > NOW() - INTERVAL '%s minutes'
                        AND (price * size) > $2
                    ORDER BY timestamp DESC
                    LIMIT 100;
                """ % lookback_minutes

                rows = await conn.fetch(query, symbol, threshold_usd)

                for row in rows:
                    usd_value = float(row['usd_value'])

                    # Determine severity based on trade size
                    if usd_value > 5000000:  # $5M+
                        severity = 'CRITICAL'
                    elif usd_value > 1000000:  # $1M+
                        severity = 'HIGH'
                    else:
                        severity = 'MEDIUM'

                    anomalies.append({
                        'type': 'WHALE_TRADE',
                        'symbol': row['symbol'],
                        'timestamp': row['timestamp'],
                        'severity': severity,
                        'details': {
                            'price': float(row['price']),
                            'size': float(row['size']),
                            'usd_value': round(usd_value, 2),
                            'side': row['side']
                        }
                    })

        return anomalies

    async def _log_anomalies(self, anomalies: List[Dict[str, Any]]):
        """
        Store detected anomalies in database.

        Args:
            anomalies: List of anomaly dicts to store
        """
        if not anomalies:
            return

        query = """
            INSERT INTO meta.anomaly_log
            (timestamp, anomaly_type, symbol, severity, details, analyzed_by_ai)
            VALUES ($1, $2, $3, $4, $5, FALSE)
        """

        async with self.pool.acquire() as conn:
            for anomaly in anomalies:
                try:
                    await conn.execute(
                        query,
                        anomaly['timestamp'],
                        anomaly['type'],
                        anomaly.get('symbol'),
                        anomaly['severity'],
                        json.dumps(anomaly['details'])
                    )
                except Exception as e:
                    logger.error(f"Error logging anomaly: {e}", exc_info=True)

    async def get_unanalyzed_anomalies(self, limit: int = 50) -> List[Dict[str, Any]]:
        """
        Retrieve anomalies that haven't been analyzed by AI yet.

        Used by Haiku Scout to get pending anomalies.

        Args:
            limit: Maximum number of anomalies to return

        Returns:
            List of anomaly records
        """
        query = """
            SELECT
                id,
                timestamp,
                anomaly_type,
                symbol,
                severity,
                details
            FROM meta.anomaly_log
            WHERE analyzed_by_ai = FALSE
            ORDER BY timestamp DESC, severity DESC
            LIMIT $1;
        """

        async with self.pool.acquire() as conn:
            rows = await conn.fetch(query, limit)

            anomalies = []
            for row in rows:
                anomalies.append({
                    'id': row['id'],
                    'timestamp': row['timestamp'],
                    'type': row['anomaly_type'],
                    'symbol': row['symbol'],
                    'severity': row['severity'],
                    'details': json.loads(row['details']) if row['details'] else {}
                })

            return anomalies

    async def mark_analyzed(self, anomaly_ids: List[int], ai_assessment: str = None, escalated: bool = False):
        """
        Mark anomalies as analyzed by AI.

        Args:
            anomaly_ids: List of anomaly log IDs to mark
            ai_assessment: Optional AI's assessment text
            escalated: Whether anomaly was escalated to Sonnet
        """
        query = """
            UPDATE meta.anomaly_log
            SET analyzed_by_ai = TRUE,
                ai_assessment = $1,
                escalated = $2
            WHERE id = ANY($3::int[])
        """

        async with self.pool.acquire() as conn:
            await conn.execute(query, ai_assessment, escalated, anomaly_ids)


async def main():
    """Standalone execution for testing."""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    # Database config
    db_config = {
        'host': 'localhost',
        'port': 5432,
        'user': 'crypto_bot',
        'password': 'your_password',  # Update with real password
        'database': 'crypto_bot'
    }

    detector = AnomalyDetector(db_config)

    try:
        await detector.connect()

        # Run detection
        anomalies = await detector.detect_all(lookback_minutes=5)

        print(f"\n=== Detected {len(anomalies)} Anomalies ===\n")
        for anomaly in anomalies:
            print(f"{anomaly['type']} - {anomaly['symbol']} ({anomaly['severity']})")
            print(f"  Timestamp: {anomaly['timestamp']}")
            print(f"  Details: {anomaly['details']}")
            print()

    finally:
        await detector.close()


if __name__ == '__main__':
    asyncio.run(main())
