"""Verify all API connections before starting development."""
import asyncio
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from config.settings import settings
from config.rss_sources import RSS_SOURCES
import aiohttp
import feedparser
from anthropic import Anthropic


async def verify_anthropic():
    """Verify Anthropic API access."""
    print("Testing Anthropic API...")
    try:
        if not settings.ANTHROPIC_API_KEY:
            print("  ❌ ANTHROPIC_API_KEY not set in .env")
            return False

        client = Anthropic(api_key=settings.ANTHROPIC_API_KEY)

        # Simple test message
        message = client.messages.create(
            model="claude-3-5-haiku-20241022",
            max_tokens=10,
            messages=[{"role": "user", "content": "Hello"}]
        )

        print(f"  ✓ Anthropic API working (model: claude-3-5-haiku)")
        return True
    except Exception as e:
        print(f"  ❌ Anthropic API failed: {e}")
        return False


async def verify_coinapi():
    """Verify CoinAPI Indexes access."""
    print("Testing CoinAPI (Indexes only)...")
    try:
        if not settings.COINAPI_API_KEY:
            print("  ❌ COINAPI_API_KEY not set in .env")
            return False

        # Test indexes list endpoint first
        # NOTE: Indexes API uses different base URL than market data API
        url = "https://rest-api.indexes.coinapi.io/v1/indexes"
        headers = {"X-CoinAPI-Key": settings.COINAPI_API_KEY.strip()}

        async with aiohttp.ClientSession() as session:
            async with session.get(url, headers=headers, timeout=10) as response:
                if response.status == 200:
                    data = await response.json()
                    print(f"  ✓ CoinAPI Indexes working ({len(data)} indexes)")

                    # Try CAPIVIX specifically
                    capivix_url = "https://rest-api.indexes.coinapi.io/v1/indexes/IDX_CAPIVIX_BTC_USD/current"
                    async with session.get(capivix_url, headers=headers, timeout=10) as cap_response:
                        if cap_response.status == 200:
                            cap_data = await cap_response.json()
                            print(f"  ✓ CAPIVIX BTC: {cap_data.get('value', 'N/A')}")

                    return True
                else:
                    error_text = await response.text()
                    print(f"  ❌ CoinAPI returned status {response.status}")
                    print(f"     Error: {error_text[:200]}")
                    return False
    except Exception as e:
        print(f"  ❌ CoinAPI failed: {e}")
        return False


async def verify_fred():
    """Verify FRED API access."""
    print("Testing FRED API...")
    try:
        if not settings.FRED_API_KEY:
            print("  ❌ FRED_API_KEY not set in .env")
            return False

        # Use requests library for simple test
        from fredapi import Fred
        fred = Fred(api_key=settings.FRED_API_KEY)

        # Test with a simple series
        data = fred.get_series('GDP', observation_start='2023-01-01', observation_end='2023-12-31')

        if data is not None and len(data) > 0:
            print(f"  ✓ FRED API working (fetched {len(data)} GDP observations)")
            return True
        else:
            print("  ❌ FRED API returned no data")
            return False
    except Exception as e:
        print(f"  ❌ FRED API failed: {e}")
        return False


async def verify_rss_feeds():
    """Verify RSS feed access."""
    print("Testing RSS feeds...")
    results = {}

    for source in RSS_SOURCES:
        if not source['enabled']:
            continue

        try:
            feed = feedparser.parse(source['url'])

            if feed.bozo:  # feedparser sets this flag for malformed feeds
                print(f"  ⚠ {source['name']}: Feed has warnings")
                results[source['name']] = False
            elif len(feed.entries) > 0:
                print(f"  ✓ {source['name']}: {len(feed.entries)} articles")
                results[source['name']] = True
            else:
                print(f"  ❌ {source['name']}: No articles found")
                results[source['name']] = False
        except Exception as e:
            print(f"  ❌ {source['name']}: {e}")
            results[source['name']] = False

    return all(results.values())


async def verify_aster():
    """Verify Aster DEX connectivity."""
    print("Testing Aster DEX connectivity...")
    try:
        if not settings.ASTER_API_KEY or not settings.ASTER_API_SECRET:
            print("  ⚠ ASTER_API_KEY or ASTER_API_SECRET not set (will skip for now)")
            return True  # Not critical for initial setup

        # Test ping endpoint
        url = f"{settings.ASTER_BASE_URL}/fapi/v1/ping"

        async with aiohttp.ClientSession() as session:
            async with session.get(url, timeout=10) as response:
                if response.status == 200:
                    print(f"  ✓ Aster DEX reachable")
                    return True
                else:
                    print(f"  ❌ Aster DEX returned status {response.status}")
                    return False
    except Exception as e:
        print(f"  ❌ Aster DEX failed: {e}")
        return False


async def main():
    """Run all API verification tests."""
    print("\n=== API Verification ===\n")

    results = {
        "Anthropic": await verify_anthropic(),
        "CoinAPI": await verify_coinapi(),
        "FRED": await verify_fred(),
        "RSS Feeds": await verify_rss_feeds(),
        "Aster DEX": await verify_aster()
    }

    print("\n=== Summary ===\n")
    for service, success in results.items():
        status = "✓" if success else "❌"
        print(f"{status} {service}")

    if all(results.values()):
        print("\n✓ All API verifications passed!\n")
        return 0
    else:
        print("\n⚠ Some API verifications failed. Please check your .env configuration.\n")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
