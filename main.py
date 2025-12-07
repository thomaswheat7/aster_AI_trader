"""
AI Trading System - Main Entry Point

Starts the three-tier AI trading system with scheduled execution.
"""

import asyncio
import signal
import sys
import structlog
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from src.execution.scheduler import run_scheduler
from config.settings import ensure_directories

logger = structlog.get_logger()


def signal_handler(sig, frame):
    """Handle shutdown signals gracefully."""
    logger.info("Shutdown signal received", signal=sig)
    sys.exit(0)


def main():
    """Main entry point for the AI trading system."""
    # Register signal handlers
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    logger.info("=" * 60)
    logger.info("AI TRADING SYSTEM STARTING")
    logger.info("=" * 60)

    # Ensure directories exist
    ensure_directories()

    # Run the scheduler
    try:
        asyncio.run(run_scheduler())
    except KeyboardInterrupt:
        logger.info("Shutdown requested by user")
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

    logger.info("AI Trading System stopped")


if __name__ == "__main__":
    main()
