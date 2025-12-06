"""
RSS News Feed Client

Fetches crypto news from multiple RSS sources with:
- Multi-source aggregation (Cointelegraph, CoinDesk, Decrypt, The Block)
- URL deduplication (hash-based)
- Title similarity detection
- Asset keyword filtering (BTC, ETH, SOL, BNB, ZEC, ASTER)
- SQLite storage with proper indexing

This is Phase 1D - fetching and storing only.
Haiku sentiment classification will be added in Phase 2B.
"""

import feedparser
import hashlib
import sqlite3
import asyncio
import aiohttp
from typing import List, Dict, Optional, Any, Set
from datetime import datetime, timedelta
from pathlib import Path
import json
import re
from difflib import SequenceMatcher

from config.settings import settings
from src.utils.logger import get_logger

logger = get_logger(__name__)


class RSSClient:
    """RSS news feed aggregator with deduplication and filtering."""

    # RSS feed sources
    RSS_SOURCES = [
        {
            "name": "cointelegraph",
            "url": "https://cointelegraph.com/rss",
            "priority": 1,
            "enabled": True
        },
        {
            "name": "coindesk",
            "url": "https://www.coindesk.com/arc/outboundfeeds/rss/",
            "priority": 1,
            "enabled": True
        },
        {
            "name": "decrypt",
            "url": "https://decrypt.co/feed",
            "priority": 2,
            "enabled": True
        },
        {
            "name": "theblock",
            "url": "https://www.theblock.co/rss.xml",
            "priority": 1,
            "enabled": True
        }
    ]

    # Asset keywords to filter for
    TRACKED_ASSETS = {
        "BTC": ["bitcoin", "btc"],
        "SOL": ["solana", "sol"],
        "BNB": ["binance coin", "bnb", "binance"],
        "ZEC": ["zcash", "zec"],
        "ASTER": ["aster", "aster dex", "asterdex"]
    }

    # General crypto keywords (for broader relevance)
    CRYPTO_KEYWORDS = [
        "crypto", "cryptocurrency", "blockchain", "defi", "nft",
        "sec", "regulation", "exchange", "wallet", "mining",
        "stablecoin", "altcoin", "market", "price", "trading"
    ]

    # Title similarity threshold (0.0 to 1.0)
    SIMILARITY_THRESHOLD = 0.85

    def __init__(self, db_path: Optional[str] = None):
        """
        Initialize RSS client.

        Args:
            db_path: Path to SQLite database (defaults to data/sentiment.db)
        """
        self.db_path = db_path or str(Path(settings.DATA_DIR) / "sentiment.db")
        self._init_database()

    def _init_database(self):
        """Initialize SQLite database with news_items table."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Check if table exists
        cursor.execute("""
            SELECT name FROM sqlite_master
            WHERE type='table' AND name='news_items'
        """)
        table_exists = cursor.fetchone() is not None

        if table_exists:
            # Table exists - check for matched_assets column
            cursor.execute("PRAGMA table_info(news_items)")
            columns = [row[1] for row in cursor.fetchall()]

            if 'matched_assets' not in columns:
                # Add missing column
                logger.info("Migrating database: adding matched_assets column")
                cursor.execute("""
                    ALTER TABLE news_items
                    ADD COLUMN matched_assets TEXT
                """)
                conn.commit()
        else:
            # Create new table
            cursor.execute("""
                CREATE TABLE news_items (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    source VARCHAR(50) NOT NULL,
                    title TEXT NOT NULL,
                    summary TEXT,
                    url TEXT UNIQUE,
                    url_hash VARCHAR(64) NOT NULL,
                    published_at DATETIME NOT NULL,
                    fetched_at DATETIME DEFAULT CURRENT_TIMESTAMP,

                    -- Asset filtering
                    matched_assets TEXT,  -- JSON array

                    -- Haiku classification results (Phase 2B)
                    processed BOOLEAN DEFAULT FALSE,
                    sentiment_score DECIMAL(4, 3),
                    relevance_score DECIMAL(4, 3),
                    urgency VARCHAR(20),
                    affected_assets TEXT,  -- JSON array
                    one_line_summary TEXT,

                    -- Escalation tracking (Phase 2B/2C)
                    escalated BOOLEAN DEFAULT FALSE,
                    escalation_reason TEXT,
                    escalation_model VARCHAR(50),
                    escalation_response TEXT,
                    escalated_at DATETIME,

                    processed_at DATETIME,
                    haiku_cost_tokens INTEGER
                )
            """)

        # Create indexes
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_news_published
            ON news_items(published_at DESC)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_news_urgency
            ON news_items(urgency, published_at DESC)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_news_unprocessed
            ON news_items(processed, fetched_at)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_news_escalated
            ON news_items(escalated, escalated_at DESC)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_news_url_hash
            ON news_items(url_hash)
        """)

        conn.commit()
        conn.close()

        logger.info(f"Database initialized: {self.db_path}")

    def _compute_url_hash(self, url: str) -> str:
        """
        Compute SHA256 hash of URL for deduplication.

        Args:
            url: URL to hash

        Returns:
            Hex digest of SHA256 hash
        """
        return hashlib.sha256(url.encode('utf-8')).hexdigest()

    def _compute_title_similarity(self, title1: str, title2: str) -> float:
        """
        Compute similarity between two titles.

        Args:
            title1: First title
            title2: Second title

        Returns:
            Similarity score 0.0 to 1.0
        """
        # Normalize titles
        t1 = title1.lower().strip()
        t2 = title2.lower().strip()

        # Use SequenceMatcher for similarity
        return SequenceMatcher(None, t1, t2).ratio()

    def _extract_matched_assets(self, text: str) -> List[str]:
        """
        Extract matched asset keywords from text.

        Args:
            text: Title + summary text to search

        Returns:
            List of matched asset symbols
        """
        text_lower = text.lower()
        matched = set()

        for asset, keywords in self.TRACKED_ASSETS.items():
            for keyword in keywords:
                # Use word boundaries for exact matches
                pattern = r'\b' + re.escape(keyword) + r'\b'
                if re.search(pattern, text_lower):
                    matched.add(asset)
                    break  # Found this asset, move to next

        return sorted(list(matched))

    def _is_crypto_relevant(self, text: str) -> bool:
        """
        Check if text contains crypto-related keywords.

        Args:
            text: Title + summary text to search

        Returns:
            True if crypto-relevant
        """
        text_lower = text.lower()

        # Check for tracked assets
        for keywords_list in self.TRACKED_ASSETS.values():
            for keyword in keywords_list:
                pattern = r'\b' + re.escape(keyword) + r'\b'
                if re.search(pattern, text_lower):
                    return True

        # Check for general crypto keywords
        for keyword in self.CRYPTO_KEYWORDS:
            pattern = r'\b' + re.escape(keyword) + r'\b'
            if re.search(pattern, text_lower):
                return True

        return False

    def _is_duplicate_url(self, url_hash: str) -> bool:
        """
        Check if URL hash already exists in database.

        Args:
            url_hash: SHA256 hash of URL

        Returns:
            True if duplicate
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute(
            "SELECT COUNT(*) FROM news_items WHERE url_hash = ?",
            (url_hash,)
        )
        count = cursor.fetchone()[0]

        conn.close()
        return count > 0

    def _is_duplicate_title(self, title: str, hours_back: int = 24) -> bool:
        """
        Check if similar title exists in recent news.

        Args:
            title: Title to check
            hours_back: How many hours to look back (default 24)

        Returns:
            True if duplicate
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Get recent titles
        cutoff_time = datetime.utcnow() - timedelta(hours=hours_back)
        cursor.execute(
            "SELECT title FROM news_items WHERE published_at > ?",
            (cutoff_time.isoformat(),)
        )

        recent_titles = [row[0] for row in cursor.fetchall()]
        conn.close()

        # Check similarity with each recent title
        for recent_title in recent_titles:
            similarity = self._compute_title_similarity(title, recent_title)
            if similarity >= self.SIMILARITY_THRESHOLD:
                logger.debug(f"Duplicate title detected (similarity: {similarity:.2f}): {title}")
                return True

        return False

    async def fetch_feed(self, source: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Fetch RSS feed from a source.

        Args:
            source: RSS source configuration

        Returns:
            List of parsed feed entries
        """
        url = source['url']
        name = source['name']

        logger.debug(f"Fetching RSS feed: {name} ({url})")

        try:
            # Use feedparser (synchronous but fast)
            feed = await asyncio.to_thread(feedparser.parse, url)

            if feed.bozo:
                # Feed has errors
                logger.warning(f"RSS feed has errors: {name} - {feed.bozo_exception}")

            entries = []
            for entry in feed.entries:
                # Parse entry
                parsed_entry = {
                    "source": name,
                    "title": entry.get('title', ''),
                    "summary": entry.get('summary', entry.get('description', '')),
                    "url": entry.get('link', ''),
                    "published_at": self._parse_published_date(entry)
                }

                entries.append(parsed_entry)

            logger.info(f"Fetched {len(entries)} entries from {name}")
            return entries

        except Exception as e:
            logger.error(f"Error fetching RSS feed {name}: {e}")
            return []

    def _parse_published_date(self, entry: Dict[str, Any]) -> datetime:
        """
        Parse published date from RSS entry.

        Args:
            entry: RSS feed entry

        Returns:
            Parsed datetime (defaults to now if not parseable)
        """
        # Try published_parsed first
        if hasattr(entry, 'published_parsed') and entry.published_parsed:
            try:
                import time
                return datetime.fromtimestamp(time.mktime(entry.published_parsed))
            except:
                pass

        # Try updated_parsed
        if hasattr(entry, 'updated_parsed') and entry.updated_parsed:
            try:
                import time
                return datetime.fromtimestamp(time.mktime(entry.updated_parsed))
            except:
                pass

        # Default to now
        return datetime.utcnow()

    def store_news_item(
        self,
        source: str,
        title: str,
        summary: str,
        url: str,
        published_at: datetime,
        matched_assets: List[str]
    ) -> Optional[int]:
        """
        Store news item to database.

        Args:
            source: Source name
            title: News title
            summary: News summary
            url: News URL
            published_at: Published datetime
            matched_assets: List of matched asset symbols

        Returns:
            ID of inserted row, or None if duplicate
        """
        url_hash = self._compute_url_hash(url)

        # Check for duplicates
        if self._is_duplicate_url(url_hash):
            logger.debug(f"Skipping duplicate URL: {url}")
            return None

        if self._is_duplicate_title(title):
            logger.debug(f"Skipping duplicate title: {title}")
            return None

        # Insert into database
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        try:
            cursor.execute("""
                INSERT INTO news_items (
                    source, title, summary, url, url_hash,
                    published_at, matched_assets
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                source,
                title,
                summary,
                url,
                url_hash,
                published_at.isoformat(),
                json.dumps(matched_assets)
            ))

            conn.commit()
            item_id = cursor.lastrowid
            logger.info(f"Stored news item {item_id}: {title[:50]}...")
            return item_id

        except sqlite3.IntegrityError as e:
            logger.warning(f"Duplicate news item (URL constraint): {url}")
            return None

        finally:
            conn.close()

    async def fetch_all_feeds(
        self,
        only_enabled: bool = True,
        filter_crypto: bool = True
    ) -> Dict[str, Any]:
        """
        Fetch all RSS feeds and store to database.

        Args:
            only_enabled: Only fetch enabled sources (default True)
            filter_crypto: Only store crypto-relevant news (default True)

        Returns:
            Summary statistics
        """
        # Filter sources
        sources = [
            s for s in self.RSS_SOURCES
            if not only_enabled or s.get('enabled', True)
        ]

        logger.info(f"Fetching {len(sources)} RSS feeds...")

        # Fetch all feeds in parallel
        tasks = [self.fetch_feed(source) for source in sources]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Process results
        total_fetched = 0
        total_stored = 0
        total_filtered = 0
        total_duplicates = 0
        source_stats = {}

        for i, result in enumerate(results):
            source = sources[i]
            source_name = source['name']

            if isinstance(result, Exception):
                logger.error(f"Failed to fetch {source_name}: {result}")
                source_stats[source_name] = {"error": str(result)}
                continue

            entries = result
            total_fetched += len(entries)

            stored = 0
            filtered = 0
            duplicates = 0

            for entry in entries:
                # Combine title and summary for filtering
                text = f"{entry['title']} {entry['summary']}"

                # Filter for crypto relevance
                if filter_crypto and not self._is_crypto_relevant(text):
                    filtered += 1
                    continue

                # Extract matched assets
                matched_assets = self._extract_matched_assets(text)

                # Store to database
                item_id = self.store_news_item(
                    source=entry['source'],
                    title=entry['title'],
                    summary=entry['summary'],
                    url=entry['url'],
                    published_at=entry['published_at'],
                    matched_assets=matched_assets
                )

                if item_id:
                    stored += 1
                else:
                    duplicates += 1

            total_stored += stored
            total_filtered += filtered
            total_duplicates += duplicates

            source_stats[source_name] = {
                "fetched": len(entries),
                "stored": stored,
                "filtered": filtered,
                "duplicates": duplicates
            }

        logger.info(
            f"RSS fetch complete: {total_stored} stored, "
            f"{total_filtered} filtered, {total_duplicates} duplicates"
        )

        return {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "total_fetched": total_fetched,
            "total_stored": total_stored,
            "total_filtered": total_filtered,
            "total_duplicates": total_duplicates,
            "sources": source_stats
        }

    def get_recent_news(
        self,
        hours_back: int = 24,
        limit: int = 50,
        only_unprocessed: bool = False
    ) -> List[Dict[str, Any]]:
        """
        Get recent news items from database.

        Args:
            hours_back: How many hours to look back (default 24)
            limit: Maximum number of items (default 50)
            only_unprocessed: Only return unprocessed items (default False)

        Returns:
            List of news items
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cutoff_time = datetime.utcnow() - timedelta(hours=hours_back)

        query = """
            SELECT * FROM news_items
            WHERE published_at > ?
        """
        params = [cutoff_time.isoformat()]

        if only_unprocessed:
            query += " AND processed = 0"

        query += " ORDER BY published_at DESC LIMIT ?"
        params.append(limit)

        cursor.execute(query, params)
        rows = cursor.fetchall()

        news_items = []
        for row in rows:
            news_items.append(dict(row))

        conn.close()
        return news_items

    def get_database_stats(self) -> Dict[str, Any]:
        """
        Get database statistics.

        Returns:
            Dictionary with stats
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Total count
        cursor.execute("SELECT COUNT(*) FROM news_items")
        total_count = cursor.fetchone()[0]

        # Unprocessed count
        cursor.execute("SELECT COUNT(*) FROM news_items WHERE processed = 0")
        unprocessed_count = cursor.fetchone()[0]

        # Escalated count
        cursor.execute("SELECT COUNT(*) FROM news_items WHERE escalated = 1")
        escalated_count = cursor.fetchone()[0]

        # Recent count (last 24h)
        cutoff_time = datetime.utcnow() - timedelta(hours=24)
        cursor.execute(
            "SELECT COUNT(*) FROM news_items WHERE published_at > ?",
            (cutoff_time.isoformat(),)
        )
        recent_count = cursor.fetchone()[0]

        # Per-source breakdown
        cursor.execute("""
            SELECT source, COUNT(*) as count
            FROM news_items
            GROUP BY source
        """)
        source_breakdown = {row[0]: row[1] for row in cursor.fetchall()}

        conn.close()

        return {
            "total_items": total_count,
            "unprocessed": unprocessed_count,
            "escalated": escalated_count,
            "recent_24h": recent_count,
            "sources": source_breakdown
        }
