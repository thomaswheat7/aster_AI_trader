"""
AI Trading System Scheduler

Orchestrates the three-tier AI system:
- Haiku Scout: Every 5 minutes (anomaly detection & news classification)
- Sonnet Tactician: Every 30 minutes + on escalations (tactical adjustments)
- Opus Strategist: Every 12 hours at 05:00 & 17:00 UTC (strategic forecasting)

Handles escalation paths and ensures proper sequencing.
"""

import asyncio
import structlog
from datetime import datetime, time, timedelta
from typing import Optional, Dict, Any
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

from src.ai.haiku_scout import HaikuScout
from src.ai.sonnet_tactician import SonnetTactician
from src.ai.opus_strategist import OpusStrategist
from src.execution.risk_manager import RiskManager
from src.context import ContextBridge, EscalationType
from src.data.market_storage import MarketDataStorage

logger = structlog.get_logger()


class AIScheduler:
    """
    Scheduler for the three-tier AI trading system.

    Coordinates execution timing and handles escalation paths.
    """

    def __init__(
        self,
        haiku: Optional[HaikuScout] = None,
        sonnet: Optional[SonnetTactician] = None,
        opus: Optional[OpusStrategist] = None,
        risk_manager: Optional[RiskManager] = None,
        context_bridge: Optional[ContextBridge] = None,
        market_storage: Optional[MarketDataStorage] = None
    ):
        """
        Initialize AI Scheduler.

        Args:
            haiku: Haiku Scout instance (created if None)
            sonnet: Sonnet Tactician instance (created if None)
            opus: Opus Strategist instance (created if None)
            risk_manager: Risk Manager instance (created if None)
            context_bridge: Context Bridge instance (created if None)
            market_storage: Market Storage instance (created if None)
        """
        self.haiku = haiku or HaikuScout()
        self.sonnet = sonnet or SonnetTactician()
        self.opus = opus or OpusStrategist()
        self.risk_manager = risk_manager or RiskManager()
        self.bridge = context_bridge or ContextBridge()
        self.storage = market_storage or MarketDataStorage()

        self.scheduler = AsyncIOScheduler()
        self.is_running = False

        # Track last execution times
        self.last_haiku_run: Optional[datetime] = None
        self.last_sonnet_run: Optional[datetime] = None
        self.last_opus_run: Optional[datetime] = None

        # Track escalation counts
        self.escalation_stats = {
            'haiku_to_sonnet': 0,
            'sonnet_to_opus': 0,
            'total_runs': {
                'haiku': 0,
                'sonnet': 0,
                'opus': 0
            }
        }

        logger.info("AI Scheduler initialized")

    # ========================================================================
    # TIER 1: HAIKU SCOUT (Every 5 minutes)
    # ========================================================================

    async def run_haiku_scout(self):
        """Run Haiku Scout scan cycle."""
        try:
            logger.info("=" * 60)
            logger.info("Starting Haiku Scout cycle")
            logger.info("=" * 60)

            # Run Haiku scan
            result = await self.haiku.run_scan()

            self.last_haiku_run = datetime.utcnow()
            self.escalation_stats['total_runs']['haiku'] += 1

            # Check if escalation to Sonnet needed
            if result.get('should_escalate'):
                logger.warning(
                    "Haiku Scout escalating to Sonnet",
                    anomalies=len(result['anomalies']),
                    reasons=result['escalation_reasons']
                )

                self.escalation_stats['haiku_to_sonnet'] += 1

                # Trigger Sonnet immediately
                await self.run_sonnet_tactician(
                    haiku_escalations=result['anomalies']
                )

            logger.info(
                "Haiku Scout cycle complete",
                anomalies=len(result['anomalies']),
                escalated=result['should_escalate']
            )

        except Exception as e:
            logger.error(f"Error in Haiku Scout cycle: {e}")
            import traceback
            traceback.print_exc()

    # ========================================================================
    # TIER 2: SONNET TACTICIAN (Every 30 min + escalations)
    # ========================================================================

    async def run_sonnet_tactician(
        self,
        haiku_escalations: Optional[list] = None
    ):
        """
        Run Sonnet Tactician analysis.

        Args:
            haiku_escalations: Anomalies escalated from Haiku (if any)
        """
        try:
            logger.info("=" * 60)
            logger.info("Starting Sonnet Tactician cycle")
            logger.info("=" * 60)

            is_scheduled = haiku_escalations is None

            # Run Sonnet analysis
            result = await self.sonnet.analyze_and_adjust(
                haiku_escalations=haiku_escalations,
                scheduled=is_scheduled
            )

            self.last_sonnet_run = datetime.utcnow()
            self.escalation_stats['total_runs']['sonnet'] += 1

            # Check if escalation to Opus needed
            if result.get('should_escalate_to_opus'):
                logger.warning(
                    "Sonnet Tactician escalating to Opus",
                    reason=result.get('escalation_reason')
                )

                self.escalation_stats['sonnet_to_opus'] += 1

                # Trigger Opus immediately
                await self.run_opus_strategist(
                    escalation_context={
                        'reason': result.get('escalation_reason'),
                        'from': 'sonnet',
                        'timestamp': datetime.utcnow()
                    }
                )

            logger.info(
                "Sonnet Tactician cycle complete",
                adjusted=result.get('applied', False),
                escalated=result.get('should_escalate_to_opus', False)
            )

        except Exception as e:
            logger.error(f"Error in Sonnet Tactician cycle: {e}")
            import traceback
            traceback.print_exc()

    # ========================================================================
    # TIER 3: OPUS STRATEGIST (12-hour + escalations)
    # ========================================================================

    async def run_opus_strategist(
        self,
        escalation_context: Optional[Dict] = None
    ):
        """
        Run Opus Strategist strategic forecast.

        Args:
            escalation_context: Context if triggered by escalation
        """
        try:
            logger.info("=" * 60)
            logger.info("Starting Opus Strategist cycle")
            logger.info("=" * 60)

            # Run Opus forecast
            result = await self.opus.create_strategic_forecast(
                escalation_context=escalation_context
            )

            self.last_opus_run = datetime.utcnow()
            self.escalation_stats['total_runs']['opus'] += 1

            # Check if we should reflect on a past prediction
            # Opus reflects 12 hours after making a prediction
            twelve_hours_ago = datetime.utcnow() - timedelta(hours=12)
            await self.opus.reflect_on_past_forecast(twelve_hours_ago)

            logger.info(
                "Opus Strategist cycle complete",
                direction=result.get('direction'),
                volatility=result.get('volatility'),
                confidence=result.get('confidence')
            )

        except Exception as e:
            logger.error(f"Error in Opus Strategist cycle: {e}")
            import traceback
            traceback.print_exc()

    # ========================================================================
    # SCHEDULER MANAGEMENT
    # ========================================================================

    def start(self):
        """Start the AI scheduler."""
        if self.is_running:
            logger.warning("Scheduler already running")
            return

        logger.info("Starting AI Scheduler")

        # Schedule Haiku Scout: Every 5 minutes
        self.scheduler.add_job(
            self.run_haiku_scout,
            trigger=IntervalTrigger(minutes=5),
            id='haiku_scout',
            name='Haiku Scout - Anomaly Detection',
            replace_existing=True
        )

        # Schedule Sonnet Tactician: Every 30 minutes
        self.scheduler.add_job(
            self.run_sonnet_tactician,
            trigger=IntervalTrigger(minutes=30),
            id='sonnet_tactician',
            name='Sonnet Tactician - Tactical Adjustment',
            replace_existing=True
        )

        # Schedule Opus Strategist: Every 12 hours at 05:00 & 17:00 UTC
        self.scheduler.add_job(
            self.run_opus_strategist,
            trigger=CronTrigger(hour='5,17', minute='0', timezone='UTC'),
            id='opus_strategist',
            name='Opus Strategist - Strategic Forecast',
            replace_existing=True
        )

        # Start scheduler
        self.scheduler.start()
        self.is_running = True

        logger.info(
            "AI Scheduler started",
            jobs=len(self.scheduler.get_jobs())
        )

        # Log scheduled jobs
        for job in self.scheduler.get_jobs():
            logger.info(f"Scheduled: {job.name} - {job.trigger}")

    def stop(self):
        """Stop the AI scheduler."""
        if not self.is_running:
            logger.warning("Scheduler not running")
            return

        logger.info("Stopping AI Scheduler")
        self.scheduler.shutdown(wait=True)
        self.is_running = False
        logger.info("AI Scheduler stopped")

    def get_status(self) -> Dict[str, Any]:
        """
        Get scheduler status and statistics.

        Returns:
            Status dictionary
        """
        jobs = []
        for job in self.scheduler.get_jobs():
            jobs.append({
                'id': job.id,
                'name': job.name,
                'next_run': str(job.next_run_time) if job.next_run_time else None
            })

        return {
            'running': self.is_running,
            'jobs': jobs,
            'last_runs': {
                'haiku': str(self.last_haiku_run) if self.last_haiku_run else None,
                'sonnet': str(self.last_sonnet_run) if self.last_sonnet_run else None,
                'opus': str(self.last_opus_run) if self.last_opus_run else None
            },
            'escalation_stats': self.escalation_stats
        }

    async def run_now(self, tier: str):
        """
        Manually trigger a specific tier to run immediately.

        Args:
            tier: 'haiku', 'sonnet', or 'opus'
        """
        tier = tier.lower()

        if tier == 'haiku':
            await self.run_haiku_scout()
        elif tier == 'sonnet':
            await self.run_sonnet_tactician()
        elif tier == 'opus':
            await self.run_opus_strategist()
        else:
            raise ValueError(f"Unknown tier: {tier}")

    # ========================================================================
    # STARTUP INITIALIZATION
    # ========================================================================

    async def initialize_system(self):
        """
        Initialize system on startup.

        Runs Opus immediately to set initial regime if needed.
        """
        logger.info("Initializing AI Trading System")

        # Check if regime exists
        regime = self.bridge.read_regime()

        if not regime:
            logger.info("No regime found - running Opus to initialize")
            await self.run_opus_strategist()
        else:
            regime_age_hours = regime.age_minutes() / 60
            logger.info(
                "Existing regime found",
                age_hours=regime_age_hours,
                direction=regime.global_state.direction_regime.value,
                volatility=regime.global_state.volatility_regime.value
            )

            # If regime is older than 12 hours, refresh it
            if regime_age_hours > 12:
                logger.info("Regime is stale - refreshing with Opus")
                await self.run_opus_strategist()

        logger.info("AI Trading System initialized successfully")


# ========================================================================
# CONVENIENCE FUNCTION
# ========================================================================

async def run_scheduler():
    """
    Run the AI scheduler indefinitely.

    This is the main entry point for the trading system.
    """
    scheduler = AIScheduler()

    # Initialize system
    await scheduler.initialize_system()

    # Start scheduler
    scheduler.start()

    try:
        # Keep running
        while True:
            await asyncio.sleep(60)  # Sleep for 1 minute

            # Log status every hour
            if datetime.utcnow().minute == 0:
                status = scheduler.get_status()
                logger.info("Scheduler Status", **status)

    except KeyboardInterrupt:
        logger.info("Shutdown requested")
    finally:
        scheduler.stop()


if __name__ == "__main__":
    # Run scheduler
    asyncio.run(run_scheduler())
