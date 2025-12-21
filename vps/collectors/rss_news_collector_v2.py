#!/usr/bin/env python3
"""
RSS News Feed Collector with Immediate Haiku Classification

Fetches crypto news from RSS sources and immediately classifies with Claude Haiku.
Runs every 5 minutes, 1-2 minutes before Haiku Scout's anomaly assessment cycle.

Flow:
1. Fetch RSS feeds (parallel)
2. For each NEW article, classify with Haiku (sentiment, relevance, urgency)
3. Store in sentiment.news_events with classification
4. Haiku Scout (running at :05) queries pre-classified news with analyzed_by_haiku=FALSE

This keeps the main Haiku Scout cycle fast and focused on anomaly assessment.
"""

import asyncio
import asyncpg
import aiohttp
import feedparser
import hashlib
import logging
import signal
import sys
import json
import anthropic
from datetime import datetime, timezone, timedelta
from typing import List, Dict, Optional
from pathlib import Path

# Add parent directories to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from config.settings import settings

# =============================================================================
# CONFIGURATION
# =============================================================================

RSS_SOURCES = [
    {"name": "cointelegraph", "url": "https://cointelegraph.com/rss", "enabled": True},
    {"name": "newsbtc", "url": "https://www.newsbtc.com/feed/", "enabled": True},
    {"name": "bitcoin_com", "url": "https://news.bitcoin.com/feed/", "enabled": True},
    {"name": "u_today", "url": "https://u.today/rss.php", "enabled": True},
    {"name": "blockzeit", "url": "https://blockzeit.com/feed/", "enabled": True}
]

TRACKED_ASSETS = {
    "BTC": ["bitcoin", "btc"],
    "ETH": ["ethereum", "eth", "ether"],
    "SOL": ["solana", "sol"],
    "HYPE": ["hyperliquid", "hype"],
    "ZEC": ["zcash", "zec"]
}

CRYPTO_KEYWORDS = [
    "crypto", "cryptocurrency", "blockchain", "defi", "nft",
    "sec", "regulation", "exchange", "wallet", "mining",
    "stablecoin", "altcoin", "market", "price", "trading"
]

COLLECTION_INTERVAL = 300  # 5 minutes

DB_CONFIG = {
    "host": "localhost",
    "port": 5432,
    "database": "crypto_trading",
    "user": "crypto_bot",
    "password": "TempPass123!"
}

LOG_FILE = "/opt/crypto_bot/logs/rss_news_collector.log"
METRIC_TYPE = "rss_news"

# =============================================================================
# LOGGING SETUP
# =============================================================================

def setup_logging():
    """Configure logging."""
    log_dir = Path(LOG_FILE).parent
    log_dir.mkdir(parents=True, exist_ok=True)

    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(LOG_FILE),
            logging.StreamHandler()
        ]
    )

logger = logging.getLogger(__name__)

# =============================================================================
# NEWS CLASSIFIER (Haiku)
# =============================================================================

class NewsClassifier:
    """Classifies news articles using Claude Haiku."""

    def __init__(self, api_key: str):
        self.client = anthropic.Anthropic(api_key=api_key)

    async def classify(self, article: Dict) -> Optional[Dict]:
        """
        Classify a news article using Claude Haiku.

        Returns dict with: sentiment, relevance, urgency, assets, escalate, summary
        """
        prompt = f"""You are a cryptocurrency market analyst. Classify this news headline for trading impact.

Headline: {article['title']}
Source: {article['source']}
Published: {article['published_at']}

Analyze and respond with ONLY a JSON object (no markdown, no explanation):

{{
  "sentiment": <float from -1.0 (very bearish) to 1.0 (very bullish)>,
  "relevance": <float from 0.0 (irrelevant) to 1.0 (highly relevant)>,
  "urgency": "<LOW|MEDIUM|HIGH|BREAKING>",
  "assets": [<list of affected asset symbols: BTC, ETH, SOL, HYPE, ZEC>],
  "escalate": <true if needs immediate Sonnet analysis, false otherwise>,
  "escalation_reason": "<reason if escalate=true, null otherwise>",
  "one_line_summary": "<concise summary in 10 words or less>"
}}

Escalate if:
- BREAKING news about regulation, exchange issues, or major adoption
- HIGH urgency with strong sentiment (<-0.7 or >0.7)
- Major market-moving events (ETF approval, regulatory action, etc.)

Respond with the JSON object only:"""

        try:
            # Make async call to Claude Haiku
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None,
                lambda: self.client.messages.create(
                    model="claude-3-5-haiku-20241022",
                    max_tokens=500,
                    temperature=0.0,
                    messages=[{"role": "user", "content": prompt}]
                )
            )

            # Parse JSON response
            classification_data = json.loads(response.content[0].text.strip())

            # Add token usage
            classification_data['tokens_used'] = response.usage.input_tokens + response.usage.output_tokens

            logger.info(
                f"Classified: {article['title'][:50]}... "
                f"(sentiment={classification_data['sentiment']:.2f}, "
                f"urgency={classification_data['urgency']}, "
                f"escalate={classification_data['escalate']})"
            )

            return classification_data

        except Exception as e:
            logger.error(f"Error classifying article: {e}", exc_info=True)
            return None

# =============================================================================
# RSS NEWS COLLECTOR
# =============================================================================

class RSSNewsCollector:
    """RSS news feed aggregator with immediate Haiku classification."""

    def __init__(self, db_pool, classifier: NewsClassifier):
        self.db_pool = db_pool
        self.classifier = classifier
        self.running = False

    async def fetch_feed(self, source: Dict) -> List[Dict]:
        """Fetch and parse a single RSS feed."""
        try:
            timeout = aiohttp.ClientTimeout(total=30)
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.get(source['url']) as response:
                    if response.status != 200:
                        logger.warning(f"Failed to fetch {source['name']}: HTTP {response.status}")
                        return []
                    content = await response.text()

            feed = feedparser.parse(content)
            if not feed.entries:
                logger.warning(f"No entries in {source['name']} feed")
                return []

            articles = []
            for entry in feed.entries:
                title = entry.get('title', '').strip()
                summary = entry.get('summary', entry.get('description', '')).strip()
                url = entry.get('link', '').strip()

                published = entry.get('published_parsed') or entry.get('updated_parsed')
                if published:
                    published_at = datetime(*published[:6], tzinfo=timezone.utc)
                else:
                    published_at = datetime.now(timezone.utc)

                if not title or not url:
                    continue

                # Check if crypto-relevant
                full_text = f"{title} {summary}".lower()
                matched_assets = self._extract_matched_assets(full_text)
                is_relevant = matched_assets or self._is_crypto_relevant(full_text)

                if not is_relevant:
                    continue

                url_hash = self._compute_url_hash(url)

                articles.append({
                    'source': source['name'],
                    'title': title,
                    'summary': summary,
                    'url': url,
                    'url_hash': url_hash,
                    'published_at': published_at,
                    'matched_assets': matched_assets
                })

            logger.info(f"Fetched {len(articles)} relevant articles from {source['name']}")
            return articles

        except Exception as e:
            logger.error(f"Error fetching {source['name']}: {e}", exc_info=True)
            return []

    async def fetch_all_feeds(self) -> List[Dict]:
        """Fetch all enabled RSS feeds concurrently."""
        enabled_sources = [s for s in RSS_SOURCES if s.get('enabled', True)]
        logger.info(f"Fetching {len(enabled_sources)} RSS feeds...")

        tasks = [self.fetch_feed(source) for source in enabled_sources]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        all_articles = []
        for source, result in zip(enabled_sources, results):
            if isinstance(result, Exception):
                logger.error(f"Exception fetching {source['name']}: {result}")
            else:
                all_articles.extend(result)

        logger.info(f"Fetched {len(all_articles)} total articles across all sources")
        return all_articles

    async def classify_and_store_article(self, article: Dict, conn) -> bool:
        """
        Classify article with Haiku and store in database.

        Returns True if stored, False if duplicate/error.
        """
        try:
            news_item_id = abs(hash(article['url_hash'])) % (10 ** 16)

            # Check for duplicate
            existing = await conn.fetchval(
                "SELECT id FROM sentiment.news_events WHERE news_item_id = $1",
                news_item_id
            )

            if existing:
                return False

            # Classify with Haiku
            classification = await self.classifier.classify(article)

            if not classification:
                # Store without classification if Haiku fails
                await conn.execute(
                    """
                    INSERT INTO sentiment.news_events
                        (news_item_id, source, title, summary, url, published_at, affected_assets)
                    VALUES ($1, $2, $3, $4, $5, $6, $7)
                    ON CONFLICT (news_item_id) DO NOTHING
                    """,
                    news_item_id,
                    article['source'],
                    article['title'],
                    article['summary'],
                    article['url'],
                    article['published_at'],
                    article['matched_assets'] or []
                )
                return True

            # Store with full classification
            await conn.execute(
                """
                INSERT INTO sentiment.news_events
                    (news_item_id, source, title, summary, url, published_at,
                     sentiment_score, relevance_score, urgency, affected_assets,
                     one_line_summary, escalated, escalation_reason, escalation_model,
                     haiku_cost_tokens, classified_at, analyzed_by_haiku)
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, $15, $16, $17)
                ON CONFLICT (news_item_id) DO NOTHING
                """,
                news_item_id,
                article['source'],
                article['title'],
                article['summary'],
                article['url'],
                article['published_at'],
                classification['sentiment'],
                classification['relevance'],
                classification['urgency'],
                classification.get('assets', article['matched_assets']) or [],
                classification.get('one_line_summary'),
                classification.get('escalate', False),
                classification.get('escalation_reason'),
                'haiku',
                classification.get('tokens_used', 0),
                datetime.now(timezone.utc),
                False  # Not yet assessed in Haiku Scout 5-min cycle
            )

            return True

        except Exception as e:
            logger.error(f"Error classifying/storing article '{article.get('title', 'Unknown')}': {e}")
            return False

    async def collect_news(self):
        """Main collection cycle - fetch, classify, and store news."""
        try:
            logger.info("Starting news collection cycle...")
            start_time = datetime.now(timezone.utc)

            # Fetch all feeds
            articles = await self.fetch_all_feeds()

            if not articles:
                logger.info("No new articles to process")
                return

            # Classify and store each article
            stored = 0
            duplicates = 0

            async with self.db_pool.acquire() as conn:
                for article in articles:
                    was_stored = await self.classify_and_store_article(article, conn)
                    if was_stored:
                        stored += 1
                    else:
                        duplicates += 1

                # Update collection status
                try:
                    await conn.execute(
                        "SELECT meta.update_status($1, $2, $3, $4)",
                        METRIC_TYPE, True, None, stored
                    )
                except Exception as e:
                    logger.warning(f"Could not update status: {e}")

            elapsed = (datetime.now(timezone.utc) - start_time).total_seconds()
            logger.info(
                f"Collection complete in {elapsed:.1f}s: "
                f"{stored} classified & stored, {duplicates} duplicates skipped"
            )

        except Exception as e:
            logger.error(f"Error in collection cycle: {e}", exc_info=True)
            async with self.db_pool.acquire() as conn:
                await conn.execute(
                    "SELECT meta.update_status($1, $2, $3, $4)",
                    METRIC_TYPE, False, str(e), 0
                )

    def _extract_matched_assets(self, text: str) -> List[str]:
        """Extract matched asset keywords from text."""
        text_lower = text.lower()
        matched = []
        for asset, keywords in TRACKED_ASSETS.items():
            if any(keyword in text_lower for keyword in keywords):
                matched.append(asset)
        return matched

    def _is_crypto_relevant(self, text: str) -> bool:
        """Check if text contains general crypto keywords."""
        text_lower = text.lower()
        return any(keyword in text_lower for keyword in CRYPTO_KEYWORDS)

    def _compute_url_hash(self, url: str) -> str:
        """Compute SHA256 hash of URL for deduplication."""
        return hashlib.sha256(url.encode('utf-8')).hexdigest()

# =============================================================================
# MAIN LOOP
# =============================================================================

async def periodic_collection(collector, interval=COLLECTION_INTERVAL):
    """Periodically collect news at :04, :09, :14, etc."""
    while collector.running:
        await collector.collect_news()

        # Calculate sleep time to next 4-minute mark
        now = datetime.now(timezone.utc)
        minutes_past_hour = now.minute
        seconds_past_minute = now.second

        # Next 4-minute mark (4, 9, 14, 19, 24, 29, 34, 39, 44, 49, 54, 59)
        next_minute = ((minutes_past_hour // 5) * 5 + 4) % 60
        if next_minute <= minutes_past_hour:
            next_minute = 4
            hours_to_add = 1
        else:
            hours_to_add = 0

        minutes_to_wait = (next_minute - minutes_past_hour) % 60
        if hours_to_add:
            minutes_to_wait += 60

        sleep_seconds = minutes_to_wait * 60 - seconds_past_minute

        logger.info(f"Next collection at :{next_minute:02d} (sleeping {sleep_seconds} seconds)")
        await asyncio.sleep(sleep_seconds)

async def main():
    """Main collector loop."""
    setup_logging()

    logger.info("=" * 80)
    logger.info("RSS News Collector with Haiku Classification Starting")
    logger.info(f"Anthropic API Key: {'*' * 20}{settings.ANTHROPIC_API_KEY[-4:]}")
    logger.info(f"Database: {DB_CONFIG['database']}@{DB_CONFIG['host']}")
    logger.info(f"Collection Interval: {COLLECTION_INTERVAL}s ({COLLECTION_INTERVAL // 60}min)")
    logger.info("=" * 80)

    # Initialize database
    pool = await asyncpg.create_pool(**DB_CONFIG, min_size=1, max_size=3)
    logger.info("Database connected")

    # Initialize classifier
    classifier = NewsClassifier(settings.ANTHROPIC_API_KEY)

    # Mark collector as running
    async with pool.acquire() as conn:
        await conn.execute("SELECT meta.set_running($1, $2)", METRIC_TYPE, True)

    # Create collector
    collector = RSSNewsCollector(pool, classifier)
    collector.running = True

    # Setup graceful shutdown
    shutdown_event = asyncio.Event()

    def signal_handler(sig, frame):
        logger.info(f"Received signal {sig}, shutting down...")
        collector.running = False
        shutdown_event.set()

    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    try:
        # Run first collection immediately
        logger.info("Running initial news collection...")
        await collector.collect_news()

        # Start periodic collection
        collection_task = asyncio.create_task(periodic_collection(collector))

        # Wait for shutdown
        await shutdown_event.wait()

        # Cancel tasks
        collection_task.cancel()

    except Exception as e:
        logger.error(f"Fatal error in main loop: {e}", exc_info=True)

    finally:
        # Cleanup
        async with pool.acquire() as conn:
            await conn.execute("SELECT meta.set_running($1, $2)", METRIC_TYPE, False)
        await pool.close()
        logger.info("RSS news collector shutdown complete")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Collector stopped by user")
        sys.exit(0)
