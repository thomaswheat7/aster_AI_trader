"""
Haiku Scout - Tier 1 AI

Lightweight tripwire agent that runs every 5 minutes to:
- Detect market anomalies
- Classify news sentiment
- Escalate critical events to Sonnet

Does NOT write to regime.json - only monitors and escalates.
"""

import asyncio
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime, timedelta
import anthropic
import structlog

from config.settings import settings
from src.context import ContextBridge, Urgency, HaikuNewsClassification
from src.data.market_storage import MarketDataStorage
from src.data.exchange_factory import ExchangeFactory
from src.data.coinapi_client import CoinAPIClient
from src.data.fred_client import FREDClient
from src.data.rss_client import RSSClient
from src.data.anomaly_detector import AnomalyDetector

logger = structlog.get_logger()


class AnomalyType:
    """Anomaly type constants"""
    PRICE_SPIKE = "price_spike"
    VOLUME_SURGE = "volume_surge"
    VOLATILITY_SPIKE = "volatility_spike"
    FUNDING_EXTREME = "funding_extreme"
    NEWS_BREAKING = "news_breaking"
    NEWS_HIGH_URGENCY = "news_high_urgency"
    ECONOMIC_RELEASE = "economic_release"
    API_ERROR = "api_error"


class HaikuScout:
    """
    Haiku Scout - Tier 1 AI Tripwire

    Runs every 5 minutes to detect anomalies and classify news.
    Escalates to Sonnet when thresholds are exceeded.
    """

    # Anomaly detection thresholds
    THRESHOLDS = {
        "price_spike_5m": 0.02,      # 2% in 5 minutes
        "price_spike_15m": 0.04,     # 4% in 15 minutes
        "volume_multiplier": 3.0,    # 3x the 20-period average
        "capivix_increase": 0.15,    # 15% increase
        "funding_rate_abs": 0.0005,  # ±0.05%
        "news_sentiment_negative": -0.7,  # Strongly negative
        "economic_release_minutes": 30,   # Within 30 minutes
        "api_error_threshold": 3     # 3 consecutive errors
    }

    def __init__(
        self,
        anthropic_api_key: Optional[str] = None,
        context_bridge: Optional[ContextBridge] = None,
        market_storage: Optional[MarketDataStorage] = None,
        anomaly_detector: Optional[AnomalyDetector] = None
    ):
        """
        Initialize Haiku Scout.

        Args:
            anthropic_api_key: Anthropic API key
            context_bridge: Context bridge instance
            market_storage: Market storage instance
            anomaly_detector: Anomaly detector instance
        """
        self.api_key = anthropic_api_key or settings.ANTHROPIC_API_KEY
        self.client = anthropic.Anthropic(api_key=self.api_key)

        self.bridge = context_bridge or ContextBridge()
        self.storage = market_storage or MarketDataStorage()

        # Initialize anomaly detector with database config from settings
        if anomaly_detector is None:
            db_config = {
                'host': settings.DB_HOST,
                'port': settings.DB_PORT,
                'user': settings.DB_USER,
                'password': settings.DB_PASSWORD,
                'database': settings.DB_NAME
            }
            self.anomaly_detector = AnomalyDetector(db_config)
        else:
            self.anomaly_detector = anomaly_detector

        self.api_error_count = 0

        logger.info("Haiku Scout initialized")

    # ========================================================================
    # MARKET ANOMALY DETECTION
    # ========================================================================

    async def detect_market_anomalies(self) -> List[Dict[str, Any]]:
        """
        Detect market anomalies using AnomalyDetector.

        Uses pre-calculated statistical anomalies instead of fetching all data.
        This keeps context small and reduces API calls.

        Returns:
            List of detected anomalies in Haiku Scout format
        """
        anomalies = []

        try:
            # Get unanalyzed anomalies from database (detected by AnomalyDetector)
            detected_anomalies = await self.anomaly_detector.get_unanalyzed_anomalies(limit=20)

            # Convert to Haiku Scout format
            for anomaly in detected_anomalies:
                anomaly_type = self._map_anomaly_type(anomaly['type'])

                anomalies.append({
                    'id': anomaly['id'],  # Store ID for marking as analyzed later
                    'type': anomaly_type,
                    'severity': anomaly['severity'],
                    'details': self._format_anomaly_details(anomaly),
                    'symbol': anomaly['symbol'],
                    'timestamp': anomaly['timestamp'],
                    'raw_details': anomaly['details']
                })

            logger.info(f"Retrieved {len(anomalies)} unanalyzed market anomalies")

        except Exception as e:
            logger.error(f"Error retrieving market anomalies: {e}", exc_info=True)
            self.api_error_count += 1

            if self.api_error_count >= self.THRESHOLDS['api_error_threshold']:
                anomalies.append({
                    'type': AnomalyType.API_ERROR,
                    'severity': 'HIGH',
                    'details': f"Anomaly detector errors: {self.api_error_count} consecutive failures",
                    'value': self.api_error_count,
                    'threshold': self.THRESHOLDS['api_error_threshold']
                })
        else:
            # Reset error count on success
            self.api_error_count = 0

        return anomalies

    def _map_anomaly_type(self, detector_type: str) -> str:
        """Map AnomalyDetector types to Haiku Scout AnomalyType constants."""
        mapping = {
            'PRICE_SPIKE': AnomalyType.PRICE_SPIKE,
            'VOLUME_SPIKE': AnomalyType.VOLUME_SURGE,
            'FUNDING_EXTREME': AnomalyType.FUNDING_EXTREME,
            'WHALE_TRADE': 'whale_trade'  # New type
        }
        return mapping.get(detector_type, detector_type.lower())

    def _format_anomaly_details(self, anomaly: Dict[str, Any]) -> str:
        """Format anomaly details for human-readable logging and AI analysis."""
        symbol = anomaly['symbol']
        details = anomaly['details']
        anomaly_type = anomaly['type']

        if anomaly_type == 'PRICE_SPIKE':
            direction = details.get('direction', 'UNKNOWN')
            pct_change = details.get('pct_change', 0)
            return f"{symbol} price {direction} {abs(pct_change):.2f}% in 5 minutes"

        elif anomaly_type == 'VOLUME_SPIKE':
            volume_ratio = details.get('volume_ratio', 0)
            return f"{symbol} volume spike: {volume_ratio:.1f}x average"

        elif anomaly_type == 'FUNDING_EXTREME':
            funding_rate = details.get('funding_rate', 0)
            z_score = details.get('z_score', 0)
            direction = details.get('direction', 'UNKNOWN')
            return f"{symbol} funding rate extreme: {funding_rate:.4f}% ({direction}, {z_score:.1f}σ)"

        elif anomaly_type == 'WHALE_TRADE':
            side = details.get('side', 'UNKNOWN')
            usd_value = details.get('usd_value', 0)
            return f"{symbol} whale {side}: ${usd_value:,.0f}"

        else:
            return f"{symbol} {anomaly_type}: {details}"

    async def check_economic_calendar(self) -> Optional[Dict[str, Any]]:
        """
        Check for upcoming high-impact economic releases.

        Returns:
            Economic release info if within threshold, None otherwise
        """
        try:
            async with FREDClient() as fred:
                upcoming = await fred.get_upcoming_releases(hours_ahead=1)

                for release in upcoming:
                    if release['hours_until'] <= (self.THRESHOLDS['economic_release_minutes'] / 60):
                        if release['impact'] in ['HIGH', 'EXTREME']:
                            return {
                                'type': AnomalyType.ECONOMIC_RELEASE,
                                'severity': 'HIGH' if release['impact'] == 'EXTREME' else 'MEDIUM',
                                'details': f"{release['name']} in {release['hours_until'] * 60:.0f} minutes",
                                'release_name': release['name'],
                                'impact': release['impact'],
                                'time': release['time']
                            }

        except Exception as e:
            logger.error(f"Error checking economic calendar: {e}")

        return None

    # ========================================================================
    # NEWS CLASSIFICATION
    # ========================================================================

    async def classify_news_item(self, news_item: Dict[str, Any]) -> Optional[HaikuNewsClassification]:
        """
        Use Haiku to classify a news item.

        Args:
            news_item: News item dictionary

        Returns:
            HaikuNewsClassification or None if classification fails
        """
        prompt = f"""You are a cryptocurrency market analyst. Classify this news headline for trading impact.

Headline: {news_item['title']}
Source: {news_item['source']}
Published: {news_item['published_at']}

Analyze and respond with ONLY a JSON object (no markdown, no explanation):

{{
  "sentiment": <float from -1.0 (very bearish) to 1.0 (very bullish)>,
  "relevance": <float from 0.0 (irrelevant) to 1.0 (highly relevant)>,
  "urgency": "<LOW|MEDIUM|HIGH|BREAKING>",
  "assets": [<list of affected asset symbols: BTC, SOL, BNB, ZEC, ASTER>],
  "escalate": <true if needs Sonnet analysis, false otherwise>,
  "escalation_reason": "<reason if escalate=true, null otherwise>",
  "one_line_summary": "<concise summary in 10 words or less>"
}}

Escalate if:
- BREAKING news about regulation, exchange issues, or major adoption
- HIGH urgency with strong sentiment (<-0.7 or >0.7)
- Major market-moving events (ETF approval, regulatory action, etc.)

Respond with the JSON object only:"""

        try:
            response = self.client.messages.create(
                model="claude-3-5-haiku-20241022",
                max_tokens=500,
                temperature=0.0,  # Deterministic
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )

            # Parse JSON response
            import json
            classification_data = json.loads(response.content[0].text.strip())

            # Create Pydantic model
            classification = HaikuNewsClassification(
                sentiment=classification_data['sentiment'],
                relevance=classification_data['relevance'],
                urgency=Urgency(classification_data['urgency']),
                assets=classification_data['assets'],
                escalate=classification_data['escalate'],
                escalation_reason=classification_data.get('escalation_reason'),
                one_line_summary=classification_data['one_line_summary']
            )

            logger.info(
                "News classified",
                title=news_item['title'][:50],
                sentiment=classification.sentiment,
                urgency=classification.urgency,
                escalate=classification.escalate
            )

            return classification

        except Exception as e:
            logger.error(f"Error classifying news: {e}")
            return None

    async def scan_and_classify_news(self) -> List[Dict[str, Any]]:
        """
        Query pre-classified news from database (classified by RSS collector).

        Returns:
            List of news escalations (if any)
        """
        escalations = []

        try:
            # Query pre-classified news that hasn't been assessed yet in this cycle
            # RSS collector already classified with Haiku when fetching
            if not self.anomaly_detector.pool:
                await self.anomaly_detector.connect()

            async with self.anomaly_detector.pool.acquire() as conn:
                unassessed_news = await conn.fetch(
                    """
                    SELECT
                        id,
                        news_item_id,
                        source,
                        title,
                        url,
                        published_at,
                        sentiment_score,
                        relevance_score,
                        urgency,
                        affected_assets,
                        one_line_summary,
                        escalated,
                        escalation_reason
                    FROM sentiment.news_events
                    WHERE analyzed_by_haiku = FALSE
                        AND sentiment_score IS NOT NULL
                        AND published_at > NOW() - INTERVAL '24 hours'
                    ORDER BY published_at DESC
                    LIMIT 20
                    """
                )

            logger.info(f"Retrieved {len(unassessed_news)} pre-classified news items")

            # Process pre-classified news
            news_ids_to_mark = []

            for news in unassessed_news:
                news_ids_to_mark.append(news['id'])

                # Check if news should be escalated
                should_escalate = news['escalated']
                sentiment = float(news['sentiment_score']) if news['sentiment_score'] else 0.0
                relevance = float(news['relevance_score']) if news['relevance_score'] else 0.0
                urgency = news['urgency'] or 'LOW'

                # Add to escalations if:
                # 1. Explicitly marked for escalation by RSS collector
                # 2. Strongly negative sentiment with high relevance
                if should_escalate:
                    escalations.append({
                        'id': news['id'],
                        'type': AnomalyType.NEWS_BREAKING if urgency == 'BREAKING' else AnomalyType.NEWS_HIGH_URGENCY,
                        'severity': 'HIGH' if urgency == 'BREAKING' else 'MEDIUM',
                        'details': f"{urgency}: {news['title'][:100]}",
                        'news_item_id': news['news_item_id'],
                        'sentiment': sentiment,
                        'relevance': relevance,
                        'summary': news['one_line_summary']
                    })

                elif sentiment < self.THRESHOLDS['news_sentiment_negative'] and relevance > 0.5:
                    escalations.append({
                        'id': news['id'],
                        'type': AnomalyType.NEWS_HIGH_URGENCY,
                        'severity': 'MEDIUM',
                        'details': f"Strongly negative news: {news['title'][:100]}",
                        'news_item_id': news['news_item_id'],
                        'sentiment': sentiment,
                        'relevance': relevance,
                        'summary': news['one_line_summary']
                    })

            # Mark news as assessed by Haiku Scout
            if news_ids_to_mark:
                async with self.anomaly_detector.pool.acquire() as conn:
                    await conn.execute(
                        """
                        UPDATE sentiment.news_events
                        SET analyzed_by_haiku = TRUE
                        WHERE id = ANY($1::int[])
                        """,
                        news_ids_to_mark
                    )

                logger.info(f"Marked {len(news_ids_to_mark)} news items as assessed")

        except Exception as e:
            logger.error(f"Error scanning pre-classified news: {e}", exc_info=True)

        return escalations

    # ========================================================================
    # MAIN SCAN CYCLE
    # ========================================================================

    async def run_scan(self) -> Dict[str, Any]:
        """
        Run complete Haiku Scout scan cycle.

        Returns:
            Scan results with anomalies and escalation decision
        """
        logger.info("Starting Haiku Scout scan")

        # Collect all anomalies
        market_anomalies = await self.detect_market_anomalies()
        economic_event = await self.check_economic_calendar()
        news_escalations = await self.scan_and_classify_news()

        all_anomalies = market_anomalies + news_escalations
        if economic_event:
            all_anomalies.append(economic_event)

        # Determine if escalation needed
        should_escalate = len(all_anomalies) > 0
        escalation_reasons = [a['details'] for a in all_anomalies]

        # If we have anomalies, get AI assessment
        ai_assessment = None
        if all_anomalies:
            ai_assessment = await self._analyze_anomalies_with_ai(all_anomalies)

        # Log to daily activity (if escalating)
        if should_escalate:
            for anomaly in all_anomalies:
                self.bridge.add_haiku_alert(
                    alert_type=anomaly['type'],
                    details=anomaly['details'],
                    escalated=True
                )

        # Mark market anomalies as analyzed in database
        market_anomaly_ids = [a['id'] for a in market_anomalies if 'id' in a]
        if market_anomaly_ids:
            await self.anomaly_detector.mark_analyzed(
                anomaly_ids=market_anomaly_ids,
                ai_assessment=ai_assessment,
                escalated=should_escalate
            )

        result = {
            'timestamp': datetime.utcnow(),
            'anomalies': all_anomalies,
            'should_escalate': should_escalate,
            'escalation_reasons': escalation_reasons,
            'market_anomalies_count': len(market_anomalies),
            'news_escalations_count': len(news_escalations),
            'economic_event': economic_event is not None,
            'ai_assessment': ai_assessment
        }

        logger.info(
            "Haiku Scout scan complete",
            anomalies=len(all_anomalies),
            should_escalate=should_escalate
        )

        return result

    async def _analyze_anomalies_with_ai(self, anomalies: List[Dict[str, Any]]) -> Optional[str]:
        """
        Use Claude Haiku to analyze detected anomalies and provide assessment.

        Only sends anomaly summaries to AI (not raw data), keeping context small.

        Args:
            anomalies: List of detected anomalies

        Returns:
            AI's text assessment of the anomalies
        """
        if not anomalies:
            return None

        # Build compact prompt with only detected anomalies
        prompt = "You are monitoring crypto markets. Analyze these detected anomalies:\n\n"

        market_anomalies = [a for a in anomalies if a.get('type') not in [
            AnomalyType.NEWS_BREAKING,
            AnomalyType.NEWS_HIGH_URGENCY
        ]]

        if market_anomalies:
            prompt += "## Market Anomalies\n"
            for anomaly in market_anomalies:
                prompt += f"- [{anomaly['severity']}] {anomaly['details']}\n"

        news_anomalies = [a for a in anomalies if a.get('type') in [
            AnomalyType.NEWS_BREAKING,
            AnomalyType.NEWS_HIGH_URGENCY
        ]]

        if news_anomalies:
            prompt += "\n## News Events\n"
            for anomaly in news_anomalies:
                prompt += f"- {anomaly['details']}\n"

        prompt += "\n## Your Task\n"
        prompt += "Provide a brief assessment (2-3 sentences):\n"
        prompt += "1. Are these anomalies significant or likely noise?\n"
        prompt += "2. Do they indicate a coordinated market move?\n"
        prompt += "3. Should Sonnet Tactician review this immediately?\n"

        try:
            response = self.client.messages.create(
                model="claude-3-5-haiku-20241022",
                max_tokens=300,
                temperature=0.0,
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )

            assessment = response.content[0].text.strip()

            logger.info("AI anomaly assessment received", assessment_length=len(assessment))

            return assessment

        except Exception as e:
            logger.error(f"Error getting AI anomaly assessment: {e}", exc_info=True)
            return None
