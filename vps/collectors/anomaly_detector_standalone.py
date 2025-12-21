#!/usr/bin/env python3
"""
Standalone Anomaly Detector for VPS

Runs every 5 minutes to detect market anomalies using statistical rules.
Logs all detected anomalies to meta.anomaly_log table.

Anomalies detected:
- Price spikes (>3% in 5 minutes, configurable per coin)
- Volume spikes (>2x 20-period average)
- Funding rate extremes (>2σ from weekly average, adaptive per coin)
- Whale trades (>$500k, configurable per coin)
"""

import asyncio
import logging
import signal
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

# Add parent directories to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.data.anomaly_detector import AnomalyDetector

# =============================================================================
# CONFIGURATION
# =============================================================================

DB_CONFIG = {
    "host": "localhost",
    "port": 5432,
    "database": "crypto_trading",
    "user": "crypto_bot",
    "password": "TempPass123!"
}

LOG_FILE = "/opt/crypto_bot/logs/anomaly_detector.log"

# Detection interval (5 minutes to align with Haiku Scout)
DETECTION_INTERVAL = 300  # seconds

# Lookback window for anomaly detection
LOOKBACK_MINUTES = 5

# =============================================================================
# LOGGING
# =============================================================================

def setup_logging():
    """Configure logging to file and console."""
    log_dir = Path(LOG_FILE).parent
    log_dir.mkdir(parents=True, exist_ok=True)

    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(LOG_FILE),
            logging.StreamHandler(sys.stdout)
        ]
    )

logger = logging.getLogger(__name__)

# =============================================================================
# MAIN DETECTOR LOOP
# =============================================================================

class StandaloneAnomalyDetector:
    """Standalone anomaly detector that runs on scheduled intervals."""

    def __init__(self, db_config, interval=DETECTION_INTERVAL, lookback_minutes=LOOKBACK_MINUTES):
        """
        Initialize detector.

        Args:
            db_config: Database connection config
            interval: Detection interval in seconds
            lookback_minutes: Minutes of data to analyze per cycle
        """
        self.db_config = db_config
        self.interval = interval
        self.lookback_minutes = lookback_minutes
        self.running = False
        self.detector = None

    async def start(self):
        """Start the anomaly detection loop."""
        self.running = True

        # Create detector instance
        config_path = Path(__file__).parent.parent.parent / 'config' / 'anomaly_thresholds.json'
        self.detector = AnomalyDetector(self.db_config, config_path=config_path)

        await self.detector.connect()
        logger.info("Anomaly detector connected to database")

        # Run detection loop
        try:
            await self.run_scheduled()
        finally:
            await self.detector.close()
            logger.info("Anomaly detector disconnected from database")

    async def run_scheduled(self):
        """Run detection on scheduled intervals aligned to clock."""
        logger.info(f"Starting scheduled anomaly detection (every {self.interval}s)")

        while self.running:
            try:
                # Run detection
                start_time = datetime.now(timezone.utc)
                logger.info(f"Running anomaly detection cycle (lookback: {self.lookback_minutes}min)")

                anomalies = await self.detector.detect_all(lookback_minutes=self.lookback_minutes)

                elapsed = (datetime.now(timezone.utc) - start_time).total_seconds()

                if anomalies:
                    logger.info(f"Detected {len(anomalies)} anomalies in {elapsed:.2f}s")
                    for anomaly in anomalies[:5]:  # Log first 5
                        logger.info(f"  - {anomaly['type']}: {anomaly['symbol']} ({anomaly['severity']})")
                    if len(anomalies) > 5:
                        logger.info(f"  ... and {len(anomalies) - 5} more")
                else:
                    logger.info(f"No anomalies detected in {elapsed:.2f}s")

                # Calculate sleep time to align to interval
                await self.sleep_until_next_interval()

            except Exception as e:
                logger.error(f"Error in detection cycle: {e}", exc_info=True)
                await asyncio.sleep(60)  # Wait 1 minute before retrying

    async def sleep_until_next_interval(self):
        """Sleep until next detection interval (aligned to clock)."""
        now = datetime.now(timezone.utc)

        # Calculate next interval (e.g., if interval=300, run at :00, :05, :10, etc.)
        minutes_per_interval = self.interval // 60
        current_minute = now.minute
        next_minute = ((current_minute // minutes_per_interval) * minutes_per_interval + minutes_per_interval) % 60

        # Calculate sleep time
        if next_minute > current_minute:
            # Same hour
            next_run = now.replace(minute=next_minute, second=0, microsecond=0)
        else:
            # Next hour
            next_run = (now + timedelta(hours=1)).replace(minute=next_minute, second=0, microsecond=0)

        sleep_seconds = (next_run - now).total_seconds()

        logger.info(f"Next detection cycle at {next_run.strftime('%H:%M:%S UTC')} (in {sleep_seconds:.0f}s)")

        await asyncio.sleep(sleep_seconds)

    def stop(self):
        """Stop the detector."""
        logger.info("Stopping anomaly detector...")
        self.running = False

# =============================================================================
# SIGNAL HANDLERS
# =============================================================================

detector_instance = None

def signal_handler(signum, frame):
    """Handle shutdown signals."""
    logger.info(f"Received signal {signum}")
    if detector_instance:
        detector_instance.stop()

# =============================================================================
# MAIN
# =============================================================================

async def main():
    """Main entry point."""
    global detector_instance

    setup_logging()

    # Register signal handlers
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    logger.info("=" * 80)
    logger.info("Standalone Anomaly Detector Starting")
    logger.info(f"Database: {DB_CONFIG['database']}@{DB_CONFIG['host']}")
    logger.info(f"Interval: {DETECTION_INTERVAL}s ({DETECTION_INTERVAL // 60}min)")
    logger.info(f"Lookback: {LOOKBACK_MINUTES}min")
    logger.info("=" * 80)

    detector_instance = StandaloneAnomalyDetector(
        db_config=DB_CONFIG,
        interval=DETECTION_INTERVAL,
        lookback_minutes=LOOKBACK_MINUTES
    )

    try:
        await detector_instance.start()
    except KeyboardInterrupt:
        logger.info("Keyboard interrupt received")
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        sys.exit(1)
    finally:
        logger.info("Anomaly detector stopped")

if __name__ == "__main__":
    asyncio.run(main())
