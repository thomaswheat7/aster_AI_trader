"""
Opus Strategist - Tier 3 AI

Strategic forecasting layer that runs every 12 hours (05:00 & 17:00 UTC).
Sets direction regime, volatility regime, and baseline confidence.
Includes self-reflection on past predictions using Oracle Memory.
"""

import anthropic
import structlog
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta

from config.settings import settings
from src.context import (
    ContextBridge, RegimeState, DirectionRegime, VolatilityRegime,
    AIModel, OpusReflection, GlobalState, PairState, Bias
)
from src.data.market_storage import MarketDataStorage
from src.data.exchange_factory import ExchangeFactory
from src.data.coinapi_client import CoinAPIClient
from src.data.fred_client import FREDClient

logger = structlog.get_logger()


class OpusStrategist:
    """
    Opus Strategist - Tier 3 AI

    Runs every 12 hours (05:00 & 17:00 UTC) + on escalations.
    Authority: Full - sets all regime parameters.
    """

    def __init__(
        self,
        anthropic_api_key: Optional[str] = None,
        context_bridge: Optional[ContextBridge] = None,
        market_storage: Optional[MarketDataStorage] = None
    ):
        """
        Initialize Opus Strategist.

        Args:
            anthropic_api_key: Anthropic API key
            context_bridge: Context bridge instance
            market_storage: Market storage instance
        """
        self.api_key = anthropic_api_key or settings.ANTHROPIC_API_KEY
        self.client = anthropic.Anthropic(api_key=self.api_key)

        self.bridge = context_bridge or ContextBridge()
        self.storage = market_storage or MarketDataStorage()

        logger.info("Opus Strategist initialized")

    # ========================================================================
    # DEEP MARKET ANALYSIS
    # ========================================================================

    async def gather_comprehensive_context(self) -> Dict[str, Any]:
        """
        Gather comprehensive market context for strategic analysis.

        Returns:
            Dictionary with extensive market metrics
        """
        context = {}

        try:
            async with ExchangeFactory.create_exchange() as exchange:
                # Get multiple timeframes for trend analysis
                candles_1h = await exchange.get_klines("BTCUSDT", "1h", limit=168)  # 7 days
                candles_4h = await exchange.get_klines("BTCUSDT", "4h", limit=168)  # 28 days
                candles_1d = await exchange.get_klines("BTCUSDT", "1d", limit=90)   # 90 days

                if candles_1h:
                    context['btc_price_current'] = candles_1h[-1]['close']
                    context['btc_price_7d_ago'] = candles_1h[0]['open']
                    context['btc_change_7d'] = (
                        (candles_1h[-1]['close'] - candles_1h[0]['open']) /
                        candles_1h[0]['open']
                    )

                    # Calculate realized volatility (standard deviation of returns)
                    returns = []
                    for i in range(1, len(candles_1h)):
                        ret = (candles_1h[i]['close'] - candles_1h[i-1]['close']) / candles_1h[i-1]['close']
                        returns.append(ret)

                    if returns:
                        import statistics
                        context['realized_vol_7d'] = statistics.stdev(returns) * (24 ** 0.5)  # Annualized

                if candles_4h:
                    context['btc_price_28d_ago'] = candles_4h[0]['open']
                    context['btc_change_28d'] = (
                        (candles_4h[-1]['close'] - candles_4h[0]['open']) /
                        candles_4h[0]['open']
                    )

                if candles_1d:
                    context['btc_price_90d_ago'] = candles_1d[0]['open']
                    context['btc_change_90d'] = (
                        (candles_1d[-1]['close'] - candles_1d[0]['open']) /
                        candles_1d[0]['open']
                    )

                    # Calculate ATR (Average True Range)
                    atr_values = []
                    for i in range(1, min(15, len(candles_1d))):  # 14-day ATR
                        high_low = candles_1d[i]['high'] - candles_1d[i]['low']
                        high_close = abs(candles_1d[i]['high'] - candles_1d[i-1]['close'])
                        low_close = abs(candles_1d[i]['low'] - candles_1d[i-1]['close'])
                        true_range = max(high_low, high_close, low_close)
                        atr_values.append(true_range)

                    if atr_values:
                        avg_atr = sum(atr_values) / len(atr_values)
                        context['atr_14d'] = avg_atr
                        context['atr_percent'] = (avg_atr / candles_1d[-1]['close']) * 100

                # Get funding rate
                funding = await exchange.get_funding_rate("BTCUSDT", limit=24)
                if funding:
                    context['funding_rate_current'] = funding[0]['fundingRate']
                    context['funding_rate_avg_24h'] = sum(f['fundingRate'] for f in funding) / len(funding)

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

        # Get economic calendar
        try:
            async with FREDClient() as fred:
                upcoming = await fred.get_upcoming_releases(hours_ahead=168)  # Next week
                high_impact = [r for r in upcoming if r['impact'] in ['HIGH', 'EXTREME']]
                context['upcoming_economic_releases'] = len(high_impact)

                if high_impact:
                    context['next_high_impact_release'] = {
                        'name': high_impact[0]['name'],
                        'hours_until': high_impact[0]['hours_until'],
                        'impact': high_impact[0]['impact']
                    }

        except Exception as e:
            logger.error(f"Error gathering FRED context: {e}")

        return context

    def build_strategic_context(
        self,
        market_context: Dict[str, Any],
        oracle_memory: Any,
        daily_activity: Any,
        current_regime: Optional[RegimeState] = None
    ) -> str:
        """
        Build comprehensive strategic context for Opus.

        Args:
            market_context: Market metrics
            oracle_memory: Oracle memory with past reflections
            daily_activity: Today's activity log
            current_regime: Current regime (if exists)

        Returns:
            Formatted context string
        """
        summary = f"""MARKET ANALYSIS (Multi-Timeframe):

Price Action:
- Current BTC: ${market_context.get('btc_price_current', 0):,.2f}
- 7-day change: {market_context.get('btc_change_7d', 0) * 100:+.2f}%
- 28-day change: {market_context.get('btc_change_28d', 0) * 100:+.2f}%
- 90-day change: {market_context.get('btc_change_90d', 0) * 100:+.2f}%

Volatility Metrics:
- CAPIVIX: {market_context.get('capivix', 'N/A')}
- 7-day Realized Vol: {market_context.get('realized_vol_7d', 0) * 100:.2f}%
- 14-day ATR: {market_context.get('atr_percent', 0):.2f}%

Funding & Liquidity:
- Current Funding: {market_context.get('funding_rate_current', 0) * 100:.4f}%
- 24h Avg Funding: {market_context.get('funding_rate_avg_24h', 0) * 100:.4f}%

Economic Calendar:
- High-impact releases (next week): {market_context.get('upcoming_economic_releases', 0)}
"""

        if market_context.get('next_high_impact_release'):
            release = market_context['next_high_impact_release']
            summary += f"- Next: {release['name']} ({release['impact']}) in {release['hours_until']:.1f}h\n"

        # Add current regime if exists
        if current_regime:
            summary += f"""
CURRENT REGIME (for reference):
- Direction: {current_regime.global_state.direction_regime.value}
- Volatility: {current_regime.global_state.volatility_regime.value}
- Confidence: {current_regime.global_state.regime_confidence:.2f}
- Age: {current_regime.age_minutes() / 60:.1f} hours
"""

        # Add oracle memory (past performance)
        if oracle_memory.reflections:
            recent_accuracy = oracle_memory.get_recent_accuracy(days=7)
            summary += f"""
YOUR RECENT PERFORMANCE (Last 7 days):
- Direction accuracy: {recent_accuracy['direction'] * 100:.1f}%
- Volatility accuracy: {recent_accuracy['volatility'] * 100:.1f}%
- Total reflections: {len(oracle_memory.reflections)}

Last 3 reflections:
"""
            for reflection in oracle_memory.reflections[-3:]:
                summary += f"  • {reflection.timestamp.strftime('%Y-%m-%d %H:%M')}: "
                summary += f"Dir {'✓' if reflection.direction_correct else '✗'}, "
                summary += f"Vol {'✓' if reflection.volatility_correct else '✗'}\n"
                summary += f"    Lesson: {reflection.what_to_improve[:80]}...\n"

        # Add today's activity summary
        summary += f"""
TODAY'S ACTIVITY:
- Haiku alerts: {len(daily_activity.haiku_alerts)}
- Sonnet adjustments: {len(daily_activity.sonnet_adjustments)}
- News escalations: {len(daily_activity.news_escalations)}
"""

        return summary

    # ========================================================================
    # STRATEGIC FORECASTING
    # ========================================================================

    async def create_strategic_forecast(
        self,
        escalation_context: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """
        Create 12-hour strategic forecast with dual regime classification.

        Args:
            escalation_context: Context if triggered by escalation

        Returns:
            Forecast result
        """
        logger.info("Starting Opus strategic forecast")

        # Gather comprehensive context
        market_context = await self.gather_comprehensive_context()
        oracle_memory = self.bridge.read_oracle_memory()
        daily_activity = self.bridge.read_daily_activity()
        current_regime = self.bridge.read_regime()

        # Build context summary
        context_summary = self.build_strategic_context(
            market_context, oracle_memory, daily_activity, current_regime
        )

        # Create Opus prompt
        prompt = self._build_opus_prompt(context_summary, escalation_context)

        try:
            # Call Opus
            response = self.client.messages.create(
                model="claude-opus-4-20250514",
                max_tokens=3000,
                temperature=0.2,
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )

            # Parse response
            import json
            forecast = json.loads(response.content[0].text.strip())

            # Store prediction for later reflection
            await self._store_prediction(forecast, market_context)

            # Apply forecast to regime
            result = self._apply_forecast(forecast, market_context)

            logger.info(
                "Opus forecast complete",
                direction=forecast['direction_regime'],
                volatility=forecast['volatility_regime'],
                confidence=forecast['baseline_confidence']
            )

            return result

        except Exception as e:
            logger.error(f"Error in Opus forecast: {e}")
            import traceback
            traceback.print_exc()
            return {'error': str(e)}

    def _build_opus_prompt(
        self,
        context_summary: str,
        escalation_context: Optional[Dict]
    ) -> str:
        """Build Opus strategic forecast prompt"""

        prompt = f"""You are Opus, the strategic AI for a crypto trading system. You run every 12 hours to set market regimes.

{context_summary}

YOUR AUTHORITY:
- Set DIRECTION regime (BULLISH/BEARISH/RANGEBOUND)
- Set VOLATILITY regime (LOW/MED/HIGH/EXTREME)
- Set baseline CONFIDENCE (0.0 to 1.0)
- Full authority - Sonnet can only adjust within ±0.5 of your baseline

YOUR TASK:
Provide a 12-hour forecast with dual regime classification.

DIRECTION REGIME Guidelines:
- BULLISH: Clear uptrend, positive momentum, higher highs/lows
- BEARISH: Clear downtrend, negative momentum, lower highs/lows
- RANGEBOUND: Consolidation, no clear trend, sideways movement

VOLATILITY REGIME Guidelines:
- LOW: ATR <1%, CAPIVIX <30, calm market
- MED: ATR 1-2%, CAPIVIX 30-50, normal conditions
- HIGH: ATR 2-4%, CAPIVIX 50-70, elevated volatility
- EXTREME: ATR >4%, CAPIVIX >70, crisis/panic

CONFIDENCE Guidelines:
- 0.8-1.0: Very high conviction, clear signals
- 0.6-0.8: Good conviction, favorable setup
- 0.4-0.6: Moderate conviction, mixed signals
- 0.2-0.4: Low conviction, uncertain
- 0.0-0.2: Very low conviction, avoid trading

"""

        if escalation_context:
            prompt += f"""
ESCALATION CONTEXT:
This forecast was triggered by: {escalation_context.get('reason', 'Unknown')}
"""

        prompt += """
Respond with ONLY a JSON object (no markdown, no explanation):

{
  "direction_regime": "<BULLISH|BEARISH|RANGEBOUND>",
  "volatility_regime": "<LOW|MED|HIGH|EXTREME>",
  "baseline_confidence": <0.0 to 1.0>,
  "analysis_summary": "<2-3 sentence market analysis>",
  "key_factors": [
    "<factor 1>",
    "<factor 2>",
    "<factor 3>"
  ],
  "risk_warnings": [
    "<warning 1 if any>",
    "<warning 2 if any>"
  ],
  "pair_recommendations": {
    "BTC/USDT": {
      "bias": "<LONG|SHORT|NEUTRAL>",
      "bias_strength": <0.0 to 1.0>,
      "position_size_modifier": <0.25 to 1.0>
    }
  },
  "self_reflection": {
    "what_i_learned_from_past": "<lesson from oracle memory>",
    "confidence_calibration": "<am I typically over/under confident?>",
    "pattern_recognition": "<what patterns am I seeing?>"
  }
}

Respond with the JSON object only:"""

        return prompt

    async def _store_prediction(
        self,
        forecast: Dict[str, Any],
        market_context: Dict[str, Any]
    ) -> None:
        """
        Store Opus prediction for later reflection.

        Args:
            forecast: Opus forecast
            market_context: Market context at prediction time
        """
        try:
            self.storage.store_oracle_prediction(
                prediction_timestamp=datetime.utcnow(),
                ai_model="opus",
                analysis_period_hours=12,
                predicted_direction=forecast['direction_regime'],
                predicted_volatility=forecast['volatility_regime'],
                regime_confidence=forecast['baseline_confidence'],
                btc_price=market_context.get('btc_price_current'),
                capivix_value=market_context.get('capivix'),
                funding_rate=market_context.get('funding_rate_current')
            )

            logger.info("Opus prediction stored for future reflection")

        except Exception as e:
            logger.error(f"Error storing prediction: {e}")

    def _apply_forecast(
        self,
        forecast: Dict[str, Any],
        market_context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Apply Opus forecast to regime state.

        Args:
            forecast: Opus forecast
            market_context: Market context

        Returns:
            Result dictionary
        """
        # Create or update regime
        regime = self.bridge.read_regime()

        if not regime:
            # Create new regime
            pair_states = {}
        else:
            pair_states = regime.pair_states

        # Update pair states from forecast
        for symbol, rec in forecast.get('pair_recommendations', {}).items():
            pair_states[symbol] = PairState(
                bias=Bias(rec['bias']),
                bias_strength=rec['bias_strength'],
                position_size_modifier=rec['position_size_modifier']
            )

        # Create new global state
        global_state = GlobalState(
            direction_regime=DirectionRegime(forecast['direction_regime']),
            volatility_regime=VolatilityRegime(forecast['volatility_regime']),
            regime_confidence=forecast['baseline_confidence'],
            opus_baseline_confidence=forecast['baseline_confidence']
        )

        # Create/update regime
        new_regime = RegimeState(
            updated_at=datetime.utcnow(),
            updated_by=AIModel.OPUS,
            global_state=global_state,
            pair_states=pair_states
        )

        # Write to regime.json
        self.bridge.write_regime(new_regime)

        result = {
            'applied': True,
            'forecast': forecast,
            'direction': forecast['direction_regime'],
            'volatility': forecast['volatility_regime'],
            'confidence': forecast['baseline_confidence']
        }

        logger.info("Opus forecast applied to regime.json")

        return result

    # ========================================================================
    # SELF-REFLECTION
    # ========================================================================

    async def reflect_on_past_forecast(
        self,
        prediction_timestamp: datetime
    ) -> Optional[OpusReflection]:
        """
        Reflect on past forecast vs actual outcomes.

        Args:
            prediction_timestamp: When the prediction was made

        Returns:
            OpusReflection if successful
        """
        try:
            # Get the prediction from database
            predictions = self.storage.get_oracle_predictions(
                ai_model="opus",
                start_time=prediction_timestamp - timedelta(minutes=5),
                end_time=prediction_timestamp + timedelta(minutes=5),
                limit=1
            )

            if not predictions:
                logger.warning("No prediction found for reflection")
                return None

            prediction = predictions[0]

            # Gather actual outcomes
            market_context = await self.gather_comprehensive_context()

            # Determine actual direction and volatility
            actual_direction = self._classify_actual_direction(market_context)
            actual_volatility = self._classify_actual_volatility(market_context)

            # Check accuracy
            direction_correct = prediction['predicted_direction'] == actual_direction
            volatility_correct = prediction['predicted_volatility'] == actual_volatility

            # Assess confidence calibration
            confidence_vs_reality = "calibrated"
            if prediction['regime_confidence'] > 0.7 and not (direction_correct and volatility_correct):
                confidence_vs_reality = "overconfident"
            elif prediction['regime_confidence'] < 0.5 and (direction_correct and volatility_correct):
                confidence_vs_reality = "underconfident"

            # Get news escalations during period
            news_count = len(self.bridge.read_daily_activity().news_escalations)

            # Create reflection
            reflection = OpusReflection(
                timestamp=datetime.utcnow(),
                analysis_period_hours=12,
                btc_price_change_percent=market_context.get('btc_change_7d', 0) * 100,
                realized_volatility=market_context.get('realized_vol_7d', 0),
                funding_rate_avg=market_context.get('funding_rate_avg_24h', 0),
                direction_correct=direction_correct,
                volatility_correct=volatility_correct,
                confidence_vs_reality=confidence_vs_reality,
                news_escalations_count=news_count,
                news_impact_summary=f"{news_count} escalations during forecast period",
                sonnet_adjustments_count=len(self.bridge.read_daily_activity().sonnet_adjustments),
                sonnet_accuracy_summary="Within ±0.5 bounds",
                what_went_well="Correctly classified direction" if direction_correct else "Accurate volatility assessment" if volatility_correct else "Maintained discipline",
                what_to_improve="Better volatility prediction" if not volatility_correct else "Better direction prediction" if not direction_correct else "Confidence calibration",
                regime_changes=[]
            )

            # Store reflection in oracle memory
            self.bridge.add_opus_reflection(reflection)

            # Update prediction outcome in database
            self.storage.update_oracle_outcome(
                prediction_timestamp=prediction_timestamp,
                ai_model="opus",
                actual_direction=actual_direction,
                actual_volatility=actual_volatility,
                actual_price_change_pct=market_context.get('btc_change_7d', 0) * 100,
                actual_realized_vol=market_context.get('realized_vol_7d', 0),
                direction_correct=direction_correct,
                volatility_correct=volatility_correct,
                confidence_vs_reality=confidence_vs_reality,
                news_escalations_count=news_count,
                what_went_well=reflection.what_went_well,
                what_to_improve=reflection.what_to_improve
            )

            logger.info(
                "Opus reflection complete",
                direction_correct=direction_correct,
                volatility_correct=volatility_correct
            )

            return reflection

        except Exception as e:
            logger.error(f"Error in reflection: {e}")
            return None

    def _classify_actual_direction(self, market_context: Dict[str, Any]) -> str:
        """Classify actual direction based on price action"""
        change_7d = market_context.get('btc_change_7d', 0)

        if change_7d > 0.05:  # >5% up
            return "BULLISH"
        elif change_7d < -0.05:  # >5% down
            return "BEARISH"
        else:
            return "RANGEBOUND"

    def _classify_actual_volatility(self, market_context: Dict[str, Any]) -> str:
        """Classify actual volatility based on metrics"""
        atr_percent = market_context.get('atr_percent', 0)
        capivix = market_context.get('capivix', 0)

        # Combine ATR and CAPIVIX
        if atr_percent > 4 or (capivix and capivix > 70):
            return "EXTREME"
        elif atr_percent > 2 or (capivix and capivix > 50):
            return "HIGH"
        elif atr_percent > 1 or (capivix and capivix > 30):
            return "MED"
        else:
            return "LOW"
