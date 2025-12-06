"""
Escalation Coordinator - State Machine

Orchestrates the 3-tier AI escalation flow:
- Haiku Scout → Sonnet Tactician → Opus Strategist
- Manages trading suspension during escalations
- Enforces 2-minute timeout mechanism
- Prioritizes news escalations
"""

import asyncio
import structlog
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
from enum import Enum

from src.context import (
    ContextBridge, RegimeState, EscalationStatus, EscalationType,
    AIModel
)
from src.ai.haiku_scout import HaikuScout, AnomalyType
from src.ai.sonnet_tactician import SonnetTactician
from src.ai.opus_strategist import OpusStrategist

logger = structlog.get_logger()


class EscalationState(str, Enum):
    """Escalation state machine states"""
    IDLE = "idle"
    HAIKU_SCAN = "haiku_scan"
    SONNET_ANALYSIS = "sonnet_analysis"
    OPUS_FORECAST = "opus_forecast"
    TRADING_SUSPENDED = "trading_suspended"
    TIMEOUT = "timeout"
    COMPLETED = "completed"


class EscalationCoordinator:
    """
    Escalation Coordinator - State Machine

    Orchestrates the 3-tier AI system:
    - Monitors escalation triggers
    - Suspends trading during critical escalations
    - Enforces 2-minute timeout for escalations
    - Prioritizes news over market anomalies
    """

    # Timeout settings
    ESCALATION_TIMEOUT_SECONDS = 120  # 2 minutes
    TRADING_SUSPENSION_TYPES = [
        EscalationType.NEWS_EVENT,
        EscalationType.ECONOMIC_RELEASE,
        EscalationType.VOLATILITY_SPIKE
    ]

    def __init__(
        self,
        context_bridge: Optional[ContextBridge] = None,
        haiku_scout: Optional[HaikuScout] = None,
        sonnet_tactician: Optional[SonnetTactician] = None,
        opus_strategist: Optional[OpusStrategist] = None
    ):
        """
        Initialize Escalation Coordinator.

        Args:
            context_bridge: Context bridge instance
            haiku_scout: Haiku Scout instance
            sonnet_tactician: Sonnet Tactician instance
            opus_strategist: Opus Strategist instance
        """
        self.bridge = context_bridge or ContextBridge()
        self.haiku = haiku_scout or HaikuScout(context_bridge=self.bridge)
        self.sonnet = sonnet_tactician or SonnetTactician(context_bridge=self.bridge)
        self.opus = opus_strategist or OpusStrategist(context_bridge=self.bridge)

        self.current_state = EscalationState.IDLE

        logger.info("Escalation Coordinator initialized")

    # ========================================================================
    # ESCALATION STATE MANAGEMENT
    # ========================================================================

    def _start_escalation(
        self,
        escalation_type: EscalationType,
        reason: str,
        suspend_trading: bool = False
    ) -> None:
        """
        Start escalation and update regime state.

        Args:
            escalation_type: Type of escalation
            reason: Escalation reason
            suspend_trading: Whether to suspend trading
        """
        regime = self.bridge.read_regime()
        if not regime:
            logger.error("No regime state found")
            return

        triggered_at = datetime.utcnow()
        timeout_at = triggered_at + timedelta(seconds=self.ESCALATION_TIMEOUT_SECONDS)

        regime.escalation_status = EscalationStatus(
            active=True,
            type=escalation_type,
            triggered_at=triggered_at,
            timeout_at=timeout_at,
            reason=reason
        )

        # Suspend trading if needed
        if suspend_trading:
            regime.global_state.no_go_active = True
            self.current_state = EscalationState.TRADING_SUSPENDED
            logger.warning(
                "Trading suspended during escalation",
                type=escalation_type,
                reason=reason
            )
        else:
            self.current_state = EscalationState.HAIKU_SCAN

        self.bridge.write_regime(regime)

        logger.info(
            "Escalation started",
            type=escalation_type,
            reason=reason,
            trading_suspended=suspend_trading,
            timeout_at=timeout_at.isoformat()
        )

    def _end_escalation(self, resolution: str) -> None:
        """
        End escalation and restore trading.

        Args:
            resolution: How the escalation was resolved
        """
        regime = self.bridge.read_regime()
        if not regime:
            logger.error("No regime state found")
            return

        if not regime.escalation_status.active:
            logger.warning("Attempted to end inactive escalation")
            return

        # Clear escalation status
        escalation_type = regime.escalation_status.type
        trading_was_suspended = regime.global_state.no_go_active

        regime.escalation_status = EscalationStatus(active=False)
        regime.global_state.no_go_active = False
        self.current_state = EscalationState.COMPLETED

        self.bridge.write_regime(regime)

        logger.info(
            "Escalation ended",
            type=escalation_type,
            resolution=resolution,
            trading_resumed=trading_was_suspended
        )

    def _check_timeout(self) -> bool:
        """
        Check if current escalation has timed out.

        Returns:
            True if timed out, False otherwise
        """
        regime = self.bridge.read_regime()
        if not regime or not regime.escalation_status.active:
            return False

        now = datetime.utcnow()
        timeout_at = regime.escalation_status.timeout_at

        if now >= timeout_at:
            logger.error(
                "Escalation timed out!",
                type=regime.escalation_status.type,
                triggered_at=regime.escalation_status.triggered_at,
                timeout_at=timeout_at
            )
            self.current_state = EscalationState.TIMEOUT
            self._end_escalation(resolution="TIMEOUT")
            return True

        return False

    # ========================================================================
    # ESCALATION PRIORITY HANDLING
    # ========================================================================

    def _categorize_anomalies(
        self,
        anomalies: List[Dict[str, Any]]
    ) -> Tuple[List[Dict], List[Dict], List[Dict]]:
        """
        Categorize anomalies by priority (news > economic > market).

        Args:
            anomalies: List of anomalies from Haiku scan

        Returns:
            Tuple of (news_escalations, economic_events, market_anomalies)
        """
        news_escalations = []
        economic_events = []
        market_anomalies = []

        for anomaly in anomalies:
            anomaly_type = anomaly.get('type')

            if anomaly_type in [AnomalyType.NEWS_BREAKING, AnomalyType.NEWS_HIGH_URGENCY]:
                news_escalations.append(anomaly)
            elif anomaly_type == AnomalyType.ECONOMIC_RELEASE:
                economic_events.append(anomaly)
            else:
                market_anomalies.append(anomaly)

        return news_escalations, economic_events, market_anomalies

    def _determine_escalation_type(
        self,
        news_count: int,
        economic_count: int,
        market_count: int
    ) -> EscalationType:
        """
        Determine escalation type based on anomaly counts.

        Args:
            news_count: Number of news escalations
            economic_count: Number of economic events
            market_count: Number of market anomalies

        Returns:
            Primary escalation type
        """
        # Priority: News > Economic > Market
        if news_count > 0:
            return EscalationType.NEWS_EVENT
        elif economic_count > 0:
            return EscalationType.ECONOMIC_RELEASE
        elif market_count > 0:
            return EscalationType.MARKET_ANOMALY
        else:
            return EscalationType.MARKET_ANOMALY

    def _should_suspend_trading(
        self,
        escalation_type: EscalationType,
        anomalies: List[Dict[str, Any]]
    ) -> bool:
        """
        Determine if trading should be suspended for this escalation.

        Args:
            escalation_type: Type of escalation
            anomalies: List of anomalies

        Returns:
            True if trading should be suspended
        """
        # Always suspend for news and economic events
        if escalation_type in self.TRADING_SUSPENSION_TYPES:
            return True

        # Suspend for HIGH severity market anomalies (≥2)
        high_severity_count = sum(
            1 for a in anomalies
            if a.get('severity') == 'HIGH'
        )

        if high_severity_count >= 2:
            return True

        return False

    # ========================================================================
    # ESCALATION FLOW
    # ========================================================================

    async def run_haiku_scan(self) -> Dict[str, Any]:
        """
        Run Haiku Scout scan and decide on escalation.

        Returns:
            Scan result with escalation decision
        """
        logger.info("Running Haiku Scout scan")
        self.current_state = EscalationState.HAIKU_SCAN

        # Run Haiku scan
        scan_result = await self.haiku.run_scan()

        if not scan_result.get('should_escalate'):
            logger.info("Haiku scan complete - no escalations")
            return {
                'escalated': False,
                'anomalies': scan_result.get('anomalies', []),
                'reason': 'No anomalies detected'
            }

        # Categorize anomalies
        anomalies = scan_result.get('anomalies', [])
        news, economic, market = self._categorize_anomalies(anomalies)

        escalation_type = self._determine_escalation_type(
            len(news), len(economic), len(market)
        )
        suspend_trading = self._should_suspend_trading(escalation_type, anomalies)

        # Start escalation
        reason = f"{len(anomalies)} anomalies: {len(news)} news, {len(economic)} economic, {len(market)} market"
        self._start_escalation(escalation_type, reason, suspend_trading)

        logger.info(
            "Haiku scan complete - escalating to Sonnet",
            type=escalation_type,
            anomalies=len(anomalies),
            trading_suspended=suspend_trading
        )

        return {
            'escalated': True,
            'escalation_type': escalation_type,
            'anomalies': anomalies,
            'news_escalations': news,
            'economic_events': economic,
            'market_anomalies': market,
            'trading_suspended': suspend_trading,
            'reason': reason
        }

    async def run_sonnet_analysis(
        self,
        haiku_escalations: List[Dict[str, Any]],
        scheduled: bool = False
    ) -> Dict[str, Any]:
        """
        Run Sonnet Tactician analysis.

        Args:
            haiku_escalations: Escalations from Haiku (if any)
            scheduled: Whether this is a scheduled run

        Returns:
            Analysis result with escalation decision
        """
        logger.info(
            "Running Sonnet Tactician analysis",
            escalations=len(haiku_escalations) if haiku_escalations else 0,
            scheduled=scheduled
        )
        self.current_state = EscalationState.SONNET_ANALYSIS

        # Check timeout
        if self._check_timeout():
            return {'error': 'Escalation timed out', 'timed_out': True}

        # Run Sonnet analysis
        result = await self.sonnet.analyze_and_adjust(
            haiku_escalations=haiku_escalations,
            scheduled=scheduled
        )

        # Check if Sonnet escalates to Opus
        if result.get('should_escalate_to_opus'):
            logger.warning(
                "Sonnet escalating to Opus",
                reason=result.get('escalation_reason')
            )
            return {
                'escalated_to_opus': True,
                'escalation_reason': result.get('escalation_reason'),
                'sonnet_result': result
            }

        # Sonnet handled it - end escalation
        if haiku_escalations and not scheduled:
            self._end_escalation(resolution="SONNET_ADJUSTMENT")

        logger.info("Sonnet analysis complete", adjusted=result.get('should_adjust'))

        return {
            'escalated_to_opus': False,
            'sonnet_result': result
        }

    async def run_opus_forecast(
        self,
        escalation_context: Optional[Dict[str, Any]] = None,
        scheduled: bool = False
    ) -> Dict[str, Any]:
        """
        Run Opus Strategist forecast.

        Args:
            escalation_context: Context from Haiku/Sonnet escalation
            scheduled: Whether this is a scheduled run

        Returns:
            Forecast result
        """
        logger.info(
            "Running Opus Strategist forecast",
            has_escalation_context=escalation_context is not None,
            scheduled=scheduled
        )
        self.current_state = EscalationState.OPUS_FORECAST

        # Check timeout
        if self._check_timeout():
            return {'error': 'Escalation timed out', 'timed_out': True}

        # Run Opus forecast
        result = await self.opus.create_strategic_forecast(
            escalation_context=escalation_context
        )

        # End escalation if this was triggered by escalation
        if escalation_context and not scheduled:
            self._end_escalation(resolution="OPUS_FORECAST")

        logger.info("Opus forecast complete", regime_set=result.get('regime_set'))

        return result

    # ========================================================================
    # MAIN COORDINATION LOGIC
    # ========================================================================

    async def run_full_escalation_flow(
        self,
        start_from_haiku: bool = True
    ) -> Dict[str, Any]:
        """
        Run full escalation flow: Haiku → Sonnet → Opus (if needed).

        Args:
            start_from_haiku: Whether to start from Haiku scan

        Returns:
            Flow result
        """
        logger.info(
            "Starting full escalation flow",
            start_from_haiku=start_from_haiku
        )

        flow_result = {
            'timestamp': datetime.utcnow(),
            'haiku_scan': None,
            'sonnet_analysis': None,
            'opus_forecast': None,
            'final_state': None,
            'trading_suspended': False,
            'timed_out': False
        }

        try:
            # Step 1: Haiku scan
            if start_from_haiku:
                haiku_result = await self.run_haiku_scan()
                flow_result['haiku_scan'] = haiku_result

                if not haiku_result.get('escalated'):
                    flow_result['final_state'] = EscalationState.IDLE
                    return flow_result

                haiku_escalations = haiku_result.get('anomalies', [])
                flow_result['trading_suspended'] = haiku_result.get('trading_suspended', False)
            else:
                haiku_escalations = None

            # Step 2: Sonnet analysis
            sonnet_result = await self.run_sonnet_analysis(
                haiku_escalations=haiku_escalations,
                scheduled=not start_from_haiku
            )
            flow_result['sonnet_analysis'] = sonnet_result

            if sonnet_result.get('timed_out'):
                flow_result['timed_out'] = True
                flow_result['final_state'] = EscalationState.TIMEOUT
                return flow_result

            # Step 3: Opus forecast (if Sonnet escalates)
            if sonnet_result.get('escalated_to_opus'):
                escalation_context = {
                    'haiku_escalations': haiku_escalations,
                    'sonnet_result': sonnet_result.get('sonnet_result'),
                    'escalation_reason': sonnet_result.get('escalation_reason')
                }

                opus_result = await self.run_opus_forecast(
                    escalation_context=escalation_context,
                    scheduled=False
                )
                flow_result['opus_forecast'] = opus_result

                if opus_result.get('timed_out'):
                    flow_result['timed_out'] = True
                    flow_result['final_state'] = EscalationState.TIMEOUT
                    return flow_result

                flow_result['final_state'] = EscalationState.COMPLETED
            else:
                flow_result['final_state'] = EscalationState.COMPLETED

            logger.info(
                "Escalation flow complete",
                final_state=flow_result['final_state'],
                trading_suspended=flow_result['trading_suspended'],
                timed_out=flow_result['timed_out']
            )

            return flow_result

        except Exception as e:
            logger.error(f"Error in escalation flow: {e}")
            import traceback
            traceback.print_exc()

            # Emergency end escalation
            self._end_escalation(resolution="ERROR")

            flow_result['error'] = str(e)
            flow_result['final_state'] = EscalationState.IDLE
            return flow_result

    async def run_scheduled_check(
        self,
        ai_tier: str = "sonnet"
    ) -> Dict[str, Any]:
        """
        Run scheduled check (without Haiku escalation trigger).

        Args:
            ai_tier: Which AI tier to run ("sonnet" or "opus")

        Returns:
            Check result
        """
        logger.info(f"Running scheduled {ai_tier} check")

        if ai_tier == "sonnet":
            return await self.run_sonnet_analysis(
                haiku_escalations=None,
                scheduled=True
            )
        elif ai_tier == "opus":
            return await self.run_opus_forecast(
                escalation_context=None,
                scheduled=True
            )
        else:
            logger.error(f"Invalid AI tier: {ai_tier}")
            return {'error': f'Invalid AI tier: {ai_tier}'}

    def get_escalation_status(self) -> Dict[str, Any]:
        """
        Get current escalation status.

        Returns:
            Escalation status summary
        """
        regime = self.bridge.read_regime()
        if not regime:
            return {'error': 'No regime state found'}

        status = regime.escalation_status

        return {
            'active': status.active,
            'type': status.type.value if status.type else None,
            'triggered_at': status.triggered_at.isoformat() if status.triggered_at else None,
            'timeout_at': status.timeout_at.isoformat() if status.timeout_at else None,
            'reason': status.reason,
            'trading_suspended': regime.global_state.no_go_active,
            'current_state': self.current_state.value
        }
