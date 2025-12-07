"""
Sonnet Tactician - Tier 2 AI

Tactical adjustment layer that runs every 30 minutes and responds to Haiku escalations.
Adjusts confidence within ±0.5 bounds from Opus baseline.
"""

import anthropic
import structlog
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta

from config.settings import settings
from src.context import (
    ContextBridge, RegimeState, DirectionRegime, VolatilityRegime,
    AIModel, EscalationType
)
from src.data.market_storage import MarketDataStorage
from src.data.exchange_factory import ExchangeFactory
from src.data.coinapi_client import CoinAPIClient

logger = structlog.get_logger()


class SonnetTactician:
    """
    Sonnet Tactician - Tier 2 AI

    Runs every 30 minutes + on Haiku escalations.
    Authority: Confidence adjustments up to ±0.5 from Opus baseline.
    """

    # Adjustment bounds
    MAX_CONFIDENCE_DELTA = 0.5
    MIN_CONFIDENCE_THRESHOLD = 0.3

    def __init__(
        self,
        anthropic_api_key: Optional[str] = None,
        context_bridge: Optional[ContextBridge] = None,
        market_storage: Optional[MarketDataStorage] = None
    ):
        """
        Initialize Sonnet Tactician.

        Args:
            anthropic_api_key: Anthropic API key
            context_bridge: Context bridge instance
            market_storage: Market storage instance
        """
        self.api_key = anthropic_api_key or settings.ANTHROPIC_API_KEY
        self.client = anthropic.Anthropic(api_key=self.api_key)

        self.bridge = context_bridge or ContextBridge()
        self.storage = market_storage or MarketDataStorage()

        logger.info("Sonnet Tactician initialized")

    # ========================================================================
    # CONTEXT GATHERING
    # ========================================================================

    async def gather_market_context(self) -> Dict[str, Any]:
        """
        Gather current market context for Sonnet analysis.

        Returns:
            Dictionary with market metrics
        """
        context = {}

        try:
            async with ExchangeFactory.create_exchange() as exchange:
                # Get recent candles for trend analysis
                candles_1h = await exchange.get_klines(
                    symbol="BTCUSDT",
                    interval="1h",
                    limit=24
                )

                if candles_1h:
                    context['btc_price_current'] = candles_1h[-1]['close']
                    context['btc_price_24h_ago'] = candles_1h[0]['open']
                    context['btc_change_24h'] = (
                        (candles_1h[-1]['close'] - candles_1h[0]['open']) /
                        candles_1h[0]['open']
                    )

                    # Calculate recent volatility
                    recent_highs = [c['high'] for c in candles_1h[-6:]]
                    recent_lows = [c['low'] for c in candles_1h[-6:]]
                    price_range = (max(recent_highs) - min(recent_lows)) / candles_1h[-1]['close']
                    context['price_range_6h'] = price_range

                # Get funding rate
                funding = await exchange.get_funding_rate(
                    symbol="BTCUSDT",
                    limit=1
                )

                if funding:
                    context['funding_rate'] = funding[0]['fundingRate']

        except Exception as e:
            logger.error(f"Error gathering exchange context: {e}")

        # Get CoinAPI indexes
        try:
            async with CoinAPIClient() as coinapi:
                indexes = await coinapi.get_all_btc_indexes(use_cache=False)
                context['capivix'] = indexes.get('CAPIVIX')
                context['vwap'] = indexes.get('VWAP')

        except Exception as e:
            logger.error(f"Error gathering CoinAPI context: {e}")

        return context

    def build_context_summary(
        self,
        regime: RegimeState,
        market_context: Dict[str, Any],
        daily_activity: Any,
        haiku_escalations: Optional[List[Dict]] = None
    ) -> str:
        """
        Build comprehensive context summary for Sonnet.

        Args:
            regime: Current regime state
            market_context: Market metrics
            daily_activity: Daily activity log
            haiku_escalations: Haiku escalation alerts

        Returns:
            Formatted context string
        """
        summary = f"""CURRENT REGIME STATE (Set by Opus at {regime.updated_at.strftime('%H:%M UTC')}):
- Direction: {regime.global_state.direction_regime.value}
- Volatility: {regime.global_state.volatility_regime.value}
- Baseline Confidence: {regime.global_state.opus_baseline_confidence:.2f}
- Current Confidence: {regime.global_state.regime_confidence:.2f}
- Age: {regime.age_minutes():.1f} minutes

MARKET CONTEXT:
- BTC Price: ${market_context.get('btc_price_current', 0):,.2f} (0 = unavailable)
- 24h Change: {market_context.get('btc_change_24h', 0) * 100:+.2f}%
- 6h Price Range: {market_context.get('price_range_6h', 0) * 100:.2f}%
- CAPIVIX: {market_context.get('capivix', 0):.1f} (0 = unavailable)
- Funding Rate: {market_context.get('funding_rate', 0) * 100:.4f}%

TODAY'S ACTIVITY (Since {daily_activity.created_at.strftime('%H:%M UTC')}):
- Haiku Alerts: {len(daily_activity.haiku_alerts)}
- Sonnet Adjustments: {len(daily_activity.sonnet_adjustments)}
"""

        # Add recent Haiku alerts
        if daily_activity.haiku_alerts:
            summary += "\nRecent Haiku Alerts:\n"
            for alert in daily_activity.haiku_alerts[-5:]:
                summary += f"  [{alert.alert_type}] {alert.details}\n"

        # Add recent Sonnet adjustments
        if daily_activity.sonnet_adjustments:
            summary += "\nRecent Sonnet Adjustments:\n"
            for adj in daily_activity.sonnet_adjustments[-3:]:
                summary += f"  [{adj.trigger}] Δ{adj.confidence_delta:+.2f}: {adj.rationale}\n"

        # Add current escalations
        if haiku_escalations:
            summary += f"\nCURRENT ESCALATIONS ({len(haiku_escalations)}):\n"
            for esc in haiku_escalations:
                summary += f"  [{esc['severity']}] {esc['type']}: {esc['details']}\n"

        return summary

    # ========================================================================
    # CONFIDENCE ADJUSTMENT
    # ========================================================================

    async def analyze_and_adjust(
        self,
        haiku_escalations: Optional[List[Dict]] = None,
        scheduled: bool = False
    ) -> Dict[str, Any]:
        """
        Analyze market and decide on confidence adjustment.

        Args:
            haiku_escalations: List of Haiku escalations (if triggered by Haiku)
            scheduled: Whether this is a scheduled run (vs escalation)

        Returns:
            Analysis result with adjustment decision
        """
        logger.info(
            "Starting Sonnet analysis",
            escalations=len(haiku_escalations) if haiku_escalations else 0,
            scheduled=scheduled
        )

        # Load current regime
        regime = self.bridge.read_regime()
        if not regime:
            logger.error("No regime state found")
            return {'error': 'No regime state'}

        # Gather context
        market_context = await self.gather_market_context()
        daily_activity = self.bridge.read_daily_activity()

        # Build context summary
        context_summary = self.build_context_summary(
            regime, market_context, daily_activity, haiku_escalations
        )

        # Create Sonnet prompt
        prompt = self._build_sonnet_prompt(
            context_summary,
            regime,
            haiku_escalations
        )

        try:
            # Call Sonnet
            response = self.client.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=2000,
                temperature=0.3,
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )

            # Parse response
            import json
            decision = json.loads(response.content[0].text.strip())

            # Validate and apply adjustment
            result = self._validate_and_apply_adjustment(
                decision, regime, market_context, haiku_escalations
            )

            logger.info(
                "Sonnet analysis complete",
                should_adjust=result.get('should_adjust'),
                should_escalate=result.get('should_escalate_to_opus')
            )

            return result

        except Exception as e:
            logger.error(f"Error in Sonnet analysis: {e}")
            import traceback
            traceback.print_exc()
            return {'error': str(e)}

    def _build_sonnet_prompt(
        self,
        context_summary: str,
        regime: RegimeState,
        haiku_escalations: Optional[List[Dict]]
    ) -> str:
        """Build Sonnet analysis prompt"""

        prompt = f"""You are Sonnet, the tactical adjustment AI for a crypto trading system.

{context_summary}

YOUR AUTHORITY:
- Adjust confidence by up to ±0.5 from Opus baseline ({regime.global_state.opus_baseline_confidence:.2f})
- Current confidence is {regime.global_state.regime_confidence:.2f}
- You can adjust between {max(0.0, regime.global_state.opus_baseline_confidence - 0.5):.2f} and {min(1.0, regime.global_state.opus_baseline_confidence + 0.5):.2f}
- CANNOT change direction or volatility regimes (only Opus can)
- MUST escalate to Opus if regime change is needed

YOUR TASK:
Analyze the current situation and decide if a confidence adjustment is warranted.

ESCALATE TO OPUS IF:
- You want to adjust by more than ±0.5
- Direction regime change needed (BULLISH↔BEARISH↔RANGEBOUND)
- Volatility regime change needed (LOW↔MED↔HIGH↔EXTREME)
- Confidence would drop below 0.3
- Major market-moving news requiring strategic reassessment

Respond with ONLY a JSON object (no markdown, no explanation):

{{
  "should_adjust": <true|false>,
  "confidence_delta": <float from -0.5 to 0.5, or 0 if no adjustment>,
  "new_confidence": <proposed new confidence level>,
  "trigger": "<what triggered this decision>",
  "rationale": "<1-2 sentence explanation>",
  "news_influenced": <true|false>,
  "should_escalate_to_opus": <true|false>,
  "escalation_reason": "<reason if escalating, null otherwise>",
  "regime_concerns": {{
    "direction_change_needed": <true|false>,
    "volatility_change_needed": <true|false>,
    "suggested_direction": "<BULLISH|BEARISH|RANGEBOUND or null>",
    "suggested_volatility": "<LOW|MED|HIGH|EXTREME or null>"
  }}
}}

Respond with the JSON object only:"""

        return prompt

    def _validate_and_apply_adjustment(
        self,
        decision: Dict[str, Any],
        regime: RegimeState,
        market_context: Dict[str, Any],
        haiku_escalations: Optional[List[Dict]]
    ) -> Dict[str, Any]:
        """
        Validate Sonnet's decision and apply if within bounds.

        Args:
            decision: Sonnet's decision JSON
            regime: Current regime state
            market_context: Market context
            haiku_escalations: Haiku escalations

        Returns:
            Result dictionary
        """
        result = {
            'timestamp': datetime.utcnow(),
            'decision': decision,
            'applied': False,
            'reason': None
        }

        # Check if escalation to Opus needed
        if decision.get('should_escalate_to_opus'):
            result['should_escalate_to_opus'] = True
            result['escalation_reason'] = decision.get('escalation_reason')
            logger.warning(
                "Sonnet escalating to Opus",
                reason=result['escalation_reason']
            )
            return result

        # Validate adjustment is within bounds
        if decision.get('should_adjust'):
            delta = decision['confidence_delta']
            new_confidence = decision['new_confidence']
            baseline = regime.global_state.opus_baseline_confidence

            # Check bounds
            if abs(delta) > self.MAX_CONFIDENCE_DELTA:
                result['reason'] = f"Adjustment {delta:+.2f} exceeds max ±{self.MAX_CONFIDENCE_DELTA}"
                result['should_escalate_to_opus'] = True
                result['escalation_reason'] = result['reason']
                return result

            if abs(new_confidence - baseline) > self.MAX_CONFIDENCE_DELTA:
                result['reason'] = f"New confidence {new_confidence:.2f} too far from baseline {baseline:.2f}"
                result['should_escalate_to_opus'] = True
                result['escalation_reason'] = result['reason']
                return result

            if new_confidence < self.MIN_CONFIDENCE_THRESHOLD:
                result['reason'] = f"New confidence {new_confidence:.2f} below minimum {self.MIN_CONFIDENCE_THRESHOLD}"
                result['should_escalate_to_opus'] = True
                result['escalation_reason'] = result['reason']
                return result

            # Apply adjustment
            regime.global_state.regime_confidence = new_confidence
            regime.updated_by = AIModel.SONNET
            regime.updated_at = datetime.utcnow()

            # Write to regime.json
            self.bridge.write_regime(regime)

            # Log to daily activity
            self.bridge.add_sonnet_adjustment(
                trigger=decision['trigger'],
                confidence_delta=delta,
                rationale=decision['rationale'],
                news_influenced=decision.get('news_influenced', False)
            )

            result['applied'] = True
            result['should_adjust'] = True
            result['old_confidence'] = regime.global_state.regime_confidence - delta
            result['new_confidence'] = new_confidence
            result['delta'] = delta

            logger.info(
                "Sonnet adjustment applied",
                delta=delta,
                new_confidence=new_confidence,
                trigger=decision['trigger']
            )

        else:
            result['should_adjust'] = False
            result['reason'] = "No adjustment warranted"
            logger.info("Sonnet: No adjustment needed")

        return result

    # ========================================================================
    # NEWS DEEP DIVE
    # ========================================================================

    async def analyze_news_escalation(self, news_escalations: List[Dict]) -> Dict[str, Any]:
        """
        Deep dive analysis on Haiku-escalated news.

        Args:
            news_escalations: List of news escalations from Haiku

        Returns:
            News analysis result
        """
        if not news_escalations:
            return {'has_news': False}

        # Build news summary
        news_summary = "ESCALATED NEWS ITEMS:\n\n"
        for i, esc in enumerate(news_escalations[:5], 1):  # Analyze top 5
            news = esc.get('news_item', {})
            classification = esc.get('classification')

            news_summary += f"{i}. {news.get('title', 'Unknown')}\n"
            news_summary += f"   Source: {news.get('source', 'Unknown')}\n"

            if classification:
                news_summary += f"   Sentiment: {classification.sentiment:.2f}\n"
                news_summary += f"   Relevance: {classification.relevance:.2f}\n"
                news_summary += f"   Urgency: {classification.urgency.value}\n"
                news_summary += f"   Summary: {classification.one_line_summary}\n"
                news_summary += f"   Escalation Reason: {classification.escalation_reason}\n"

            news_summary += "\n"

        prompt = f"""{news_summary}

As Sonnet Tactician, analyze these news items and their potential market impact.

Consider:
- Regulatory impact (SEC actions, policy changes)
- Exchange risk (withdrawals, failures, hacks)
- Adoption news (institutional, corporate)
- Technical developments (upgrades, vulnerabilities)
- Macro factors (correlation with escalations)

Respond with ONLY a JSON object:

{{
  "overall_impact": "<CRITICAL|HIGH|MEDIUM|LOW>",
  "direction_impact": "<BULLISH|BEARISH|NEUTRAL>",
  "volatility_impact": "<INCREASE|DECREASE|NEUTRAL>",
  "confidence_impact": <-1.0 to 1.0, negative = reduce confidence>,
  "key_concerns": ["concern1", "concern2"],
  "recommended_action": "<ESCALATE_TO_OPUS|ADJUST_CONFIDENCE|MONITOR>",
  "rationale": "<2-3 sentence summary>"
}}

JSON only:"""

        try:
            response = self.client.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=1000,
                temperature=0.2,
                messages=[{"role": "user", "content": prompt}]
            )

            import json
            analysis = json.loads(response.content[0].text.strip())
            analysis['has_news'] = True
            analysis['news_count'] = len(news_escalations)

            logger.info(
                "News deep dive complete",
                impact=analysis['overall_impact'],
                action=analysis['recommended_action']
            )

            return analysis

        except Exception as e:
            logger.error(f"Error in news deep dive: {e}")
            return {'has_news': True, 'error': str(e)}
