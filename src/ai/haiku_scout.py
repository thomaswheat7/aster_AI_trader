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
        market_storage: Optional[MarketDataStorage] = None
    ):
        """
        Initialize Haiku Scout.

        Args:
            anthropic_api_key: Anthropic API key
            context_bridge: Context bridge instance
            market_storage: Market storage instance
        """
        self.api_key = anthropic_api_key or settings.ANTHROPIC_API_KEY
        self.client = anthropic.Anthropic(api_key=self.api_key)

        self.bridge = context_bridge or ContextBridge()
        self.storage = market_storage or MarketDataStorage()

        self.api_error_count = 0

        logger.info("Haiku Scout initialized")

    # ========================================================================
    # MARKET ANOMALY DETECTION
    # ========================================================================

    async def detect_market_anomalies(self) -> List[Dict[str, Any]]:
        """
        Detect market anomalies using deterministic thresholds.

        Returns:
            List of detected anomalies
        """
        anomalies = []

        try:
            async with ExchangeFactory.create_exchange() as exchange:
                # Get recent BTCUSDT candles (5m timeframe)
                candles_5m = await exchange.get_klines(
                    symbol="BTCUSDT",
                    interval="5m",
                    limit=20
                )

                if candles_5m and len(candles_5m) >= 2:
                    # Check price spike (5 minutes)
                    latest = candles_5m[-1]
                    previous = candles_5m[-2]

                    price_change = (latest['close'] - previous['close']) / previous['close']

                    if abs(price_change) > self.THRESHOLDS['price_spike_5m']:
                        anomalies.append({
                            'type': AnomalyType.PRICE_SPIKE,
                            'severity': 'HIGH' if abs(price_change) > 0.03 else 'MEDIUM',
                            'details': f"BTC price moved {price_change * 100:.2f}% in 5 minutes",
                            'value': price_change,
                            'threshold': self.THRESHOLDS['price_spike_5m']
                        })

                # Check 15-minute price movement
                if len(candles_5m) >= 4:
                    price_15m_ago = candles_5m[-4]['close']
                    price_now = candles_5m[-1]['close']
                    price_change_15m = (price_now - price_15m_ago) / price_15m_ago

                    if abs(price_change_15m) > self.THRESHOLDS['price_spike_15m']:
                        anomalies.append({
                            'type': AnomalyType.PRICE_SPIKE,
                            'severity': 'HIGH',
                            'details': f"BTC price moved {price_change_15m * 100:.2f}% in 15 minutes",
                            'value': price_change_15m,
                            'threshold': self.THRESHOLDS['price_spike_15m']
                        })

                # Check volume surge
                if len(candles_5m) >= 20:
                    recent_volume = candles_5m[-1]['volume']
                    avg_volume = sum(c['volume'] for c in candles_5m[-20:-1]) / 19

                    if avg_volume > 0:
                        volume_ratio = recent_volume / avg_volume

                        if volume_ratio > self.THRESHOLDS['volume_multiplier']:
                            anomalies.append({
                                'type': AnomalyType.VOLUME_SURGE,
                                'severity': 'MEDIUM',
                                'details': f"Volume is {volume_ratio:.1f}x the 20-period average",
                                'value': volume_ratio,
                                'threshold': self.THRESHOLDS['volume_multiplier']
                            })

                # Check funding rate
                funding_history = await exchange.get_funding_rate(
                    symbol="BTCUSDT",
                    limit=1
                )

                if funding_history:
                    funding_rate = funding_history[0]['fundingRate']

                    if abs(funding_rate) > self.THRESHOLDS['funding_rate_abs']:
                        anomalies.append({
                            'type': AnomalyType.FUNDING_EXTREME,
                            'severity': 'HIGH' if abs(funding_rate) > 0.001 else 'MEDIUM',
                            'details': f"Funding rate at {funding_rate * 100:.4f}% (extreme)",
                            'value': funding_rate,
                            'threshold': self.THRESHOLDS['funding_rate_abs']
                        })

        except Exception as e:
            logger.error(f"Error detecting market anomalies: {e}")
            self.api_error_count += 1

            if self.api_error_count >= self.THRESHOLDS['api_error_threshold']:
                anomalies.append({
                    'type': AnomalyType.API_ERROR,
                    'severity': 'HIGH',
                    'details': f"Exchange API errors: {self.api_error_count} consecutive failures",
                    'value': self.api_error_count,
                    'threshold': self.THRESHOLDS['api_error_threshold']
                })
        else:
            # Reset error count on success
            self.api_error_count = 0

        # Check CAPIVIX volatility spike
        try:
            async with CoinAPIClient() as coinapi:
                indexes = await coinapi.get_all_btc_indexes(use_cache=False)
                current_capivix = indexes.get('CAPIVIX')

                if current_capivix:
                    # Get previous CAPIVIX from database
                    recent_indexes = self.storage.get_coinapi_indexes(
                        index_name='CAPIVIX',
                        limit=2
                    )

                    if len(recent_indexes) >= 2:
                        previous_capivix = recent_indexes[1]['value']
                        capivix_change = (current_capivix - previous_capivix) / previous_capivix

                        if capivix_change > self.THRESHOLDS['capivix_increase']:
                            anomalies.append({
                                'type': AnomalyType.VOLATILITY_SPIKE,
                                'severity': 'HIGH',
                                'details': f"CAPIVIX jumped {capivix_change * 100:.1f}% (from {previous_capivix:.1f} to {current_capivix:.1f})",
                                'value': capivix_change,
                                'threshold': self.THRESHOLDS['capivix_increase']
                            })

        except Exception as e:
            logger.error(f"Error checking CAPIVIX: {e}")

        return anomalies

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
        Fetch latest news and classify with Haiku.

        Returns:
            List of news escalations (if any)
        """
        escalations = []

        try:
            # Fetch latest news
            rss = RSSClient()
            news_items = await rss.fetch_all_feeds()

            logger.info(f"Fetched {len(news_items)} news items")

            # Classify each news item
            for item in news_items:
                classification = await self.classify_news_item(item)

                if classification:
                    # Store in database
                    self.storage.store_news_event(
                        news_item_id=item.get('id', hash(item['url'])),
                        source=item['source'],
                        title=item['title'],
                        url=item['url'],
                        published_at=item['published_at'],
                        sentiment_score=classification.sentiment,
                        relevance_score=classification.relevance,
                        urgency=classification.urgency.value,
                        affected_assets=classification.assets,
                        one_line_summary=classification.one_line_summary,
                        escalated=classification.escalate,
                        escalation_reason=classification.escalation_reason,
                        escalation_model="haiku"
                    )

                    # Add to escalations if needed
                    if classification.escalate:
                        escalations.append({
                            'type': AnomalyType.NEWS_BREAKING if classification.urgency == Urgency.BREAKING else AnomalyType.NEWS_HIGH_URGENCY,
                            'severity': 'HIGH' if classification.urgency == Urgency.BREAKING else 'MEDIUM',
                            'details': f"{classification.urgency.value}: {item['title'][:100]}",
                            'news_item': item,
                            'classification': classification
                        })

                    # Check for strongly negative sentiment
                    elif (classification.sentiment < self.THRESHOLDS['news_sentiment_negative'] and
                          classification.relevance > 0.5):
                        escalations.append({
                            'type': AnomalyType.NEWS_HIGH_URGENCY,
                            'severity': 'MEDIUM',
                            'details': f"Strongly negative news: {item['title'][:100]}",
                            'news_item': item,
                            'classification': classification
                        })

        except Exception as e:
            logger.error(f"Error scanning news: {e}")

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

        # Log to daily activity (if escalating)
        if should_escalate:
            for anomaly in all_anomalies:
                self.bridge.add_haiku_alert(
                    alert_type=anomaly['type'],
                    details=anomaly['details'],
                    escalated=True
                )

        result = {
            'timestamp': datetime.utcnow(),
            'anomalies': all_anomalies,
            'should_escalate': should_escalate,
            'escalation_reasons': escalation_reasons,
            'market_anomalies_count': len(market_anomalies),
            'news_escalations_count': len(news_escalations),
            'economic_event': economic_event is not None
        }

        logger.info(
            "Haiku Scout scan complete",
            anomalies=len(all_anomalies),
            should_escalate=should_escalate
        )

        return result
