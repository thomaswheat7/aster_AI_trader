"""
RSS News Feed Test

Tests the RSS client for crypto news aggregation:
- Fetching from multiple RSS sources
- URL deduplication
- Title similarity detection
- Asset keyword filtering
- SQLite storage
- Database statistics
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from src.data.rss_client import RSSClient
from datetime import datetime


async def test_rss_client():
    """Test RSS news feed client."""
    print("\n" + "="*70)
    print("  RSS NEWS FEED TEST")
    print("="*70 + "\n")

    # Initialize client
    client = RSSClient()

    # Test 1: Display RSS sources
    print("Test 1: RSS Feed Sources")
    print("-" * 70)
    print(f"Configured {len(client.RSS_SOURCES)} RSS sources:\n")
    for source in client.RSS_SOURCES:
        enabled = "✓" if source.get('enabled', True) else "✗"
        print(f"  {enabled} {source['name']}")
        print(f"    URL: {source['url']}")
        print(f"    Priority: {source['priority']}\n")

    # Test 2: Display tracked assets
    print("\nTest 2: Tracked Assets & Keywords")
    print("-" * 70)
    print(f"Tracking {len(client.TRACKED_ASSETS)} assets:\n")
    for asset, keywords in client.TRACKED_ASSETS.items():
        print(f"  • {asset}: {', '.join(keywords)}")

    print(f"\nGeneral crypto keywords ({len(client.CRYPTO_KEYWORDS)}):")
    print(f"  {', '.join(client.CRYPTO_KEYWORDS[:10])}...\n")

    # Test 3: Fetch all RSS feeds
    print("\nTest 3: Fetch All RSS Feeds")
    print("-" * 70)
    try:
        print("Fetching RSS feeds (this may take 10-20 seconds)...\n")
        stats = await client.fetch_all_feeds(
            only_enabled=True,
            filter_crypto=True
        )

        print(f"✓ RSS Fetch Complete at {stats['timestamp']}\n")
        print("Summary:")
        print(f"  Total fetched: {stats['total_fetched']}")
        print(f"  Total stored: {stats['total_stored']}")
        print(f"  Filtered out (non-crypto): {stats['total_filtered']}")
        print(f"  Duplicates skipped: {stats['total_duplicates']}\n")

        print("Per-source breakdown:")
        for source_name, source_stats in stats['sources'].items():
            if 'error' in source_stats:
                print(f"  ✗ {source_name}: {source_stats['error']}")
            else:
                print(f"  ✓ {source_name}:")
                print(f"    Fetched: {source_stats['fetched']}")
                print(f"    Stored: {source_stats['stored']}")
                print(f"    Filtered: {source_stats['filtered']}")
                print(f"    Duplicates: {source_stats['duplicates']}")

    except Exception as e:
        print(f"✗ Error: {e}")
        import traceback
        traceback.print_exc()

    # Test 4: Get recent news
    print("\n\nTest 4: Recent News Items (Last 24 Hours)")
    print("-" * 70)
    try:
        recent = client.get_recent_news(hours_back=24, limit=10)

        if recent:
            print(f"✓ Found {len(recent)} recent news items:\n")
            for i, item in enumerate(recent, 1):
                print(f"{i}. {item['title']}")
                print(f"   Source: {item['source']}")
                print(f"   Published: {item['published_at']}")

                # Parse matched assets
                import json
                matched_assets = json.loads(item.get('matched_assets', '[]'))
                if matched_assets:
                    print(f"   Assets: {', '.join(matched_assets)}")

                print(f"   URL: {item['url'][:60]}...")
                print()
        else:
            print("  ⚠ No recent news items found")
            print("  This is normal on first run - RSS feeds fetched above should populate database\n")

    except Exception as e:
        print(f"✗ Error: {e}")

    # Test 5: Database statistics
    print("\nTest 5: Database Statistics")
    print("-" * 70)
    try:
        db_stats = client.get_database_stats()

        print(f"✓ Database Statistics:\n")
        print(f"  Total news items: {db_stats['total_items']}")
        print(f"  Unprocessed (awaiting Haiku): {db_stats['unprocessed']}")
        print(f"  Escalated: {db_stats['escalated']}")
        print(f"  Recent (last 24h): {db_stats['recent_24h']}\n")

        print("  Per-source breakdown:")
        for source, count in db_stats['sources'].items():
            print(f"    • {source}: {count} items")

    except Exception as e:
        print(f"✗ Error: {e}")

    # Test 6: Test deduplication
    print("\n\nTest 6: Deduplication Testing")
    print("-" * 70)
    try:
        # Get a recent item to test with
        recent = client.get_recent_news(hours_back=24, limit=1)

        if recent:
            test_item = recent[0]
            print(f"Testing with: {test_item['title'][:50]}...\n")

            # Test URL hash deduplication
            url_hash = client._compute_url_hash(test_item['url'])
            is_dup_url = client._is_duplicate_url(url_hash)
            print(f"  URL hash deduplication: {'✓' if is_dup_url else '✗'} (should be True)")

            # Test title similarity
            is_dup_title = client._is_duplicate_title(test_item['title'])
            print(f"  Title similarity detection: {'✓' if is_dup_title else '✗'} (should be True)")

            # Test similarity with slight variation
            modified_title = test_item['title'].replace("Bitcoin", "BTC").replace("bitcoin", "btc")
            similarity = client._compute_title_similarity(test_item['title'], modified_title)
            print(f"  Title similarity score: {similarity:.2f}")
            print(f"    (threshold: {client.SIMILARITY_THRESHOLD})")

        else:
            print("  ⚠ No items to test deduplication with")

    except Exception as e:
        print(f"✗ Error: {e}")

    # Test 7: Test asset extraction
    print("\n\nTest 7: Asset Keyword Extraction")
    print("-" * 70)
    try:
        test_texts = [
            "Bitcoin surges past $50K as ETH gains momentum",
            "Solana network experiences outage, SOL price drops",
            "SEC approves spot Bitcoin ETF applications",
            "Aster DEX launches new trading pairs for BNB",
            "General crypto market update with no specific assets"
        ]

        print("Testing asset extraction on sample texts:\n")
        for text in test_texts:
            matched = client._extract_matched_assets(text)
            is_relevant = client._is_crypto_relevant(text)

            print(f"  Text: {text[:50]}...")
            print(f"  Matched assets: {matched if matched else 'None'}")
            print(f"  Crypto relevant: {is_relevant}")
            print()

    except Exception as e:
        print(f"✗ Error: {e}")

    print("\n" + "="*70)
    print("  TEST COMPLETE")
    print("="*70 + "\n")

    print("Summary:")
    print("  If all tests passed, Phase 1D is complete!")
    print("  - RSS feeds fetching from 4 sources")
    print("  - URL and title deduplication working")
    print("  - Asset keyword filtering operational")
    print("  - SQLite storage functional")
    print("  - Ready for Phase 2B: Haiku sentiment classification")
    print()


if __name__ == "__main__":
    asyncio.run(test_rss_client())
