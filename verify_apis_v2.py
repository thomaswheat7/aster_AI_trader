"""Verify all API connections before starting development - Enhanced version."""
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

        client = Anthropic(api_key=settings.ANTHROPIC_API_KEY.strip())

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

        # Test indexes endpoint - list all available indexes
        # NOTE: Indexes API uses different base URL than market data API
        url = "https://rest-api.indexes.coinapi.io/v1/indexes"
        headers = {"X-CoinAPI-Key": settings.COINAPI_API_KEY.strip()}

        async with aiohttp.ClientSession() as session:
            async with session.get(url, headers=headers, timeout=10) as response:
                if response.status == 200:
                    data = await response.json()
                    print(f"  ✓ CoinAPI Indexes working ({len(data)} indexes accessible)")

                    # Now try CAPIVIX index specifically
                    capivix_url = "https://rest-api.indexes.coinapi.io/v1/indexes/IDX_CAPIVIX_BTC_USD/current"
                    async with session.get(capivix_url, headers=headers, timeout=10) as cap_response:
                        if cap_response.status == 200:
                            cap_data = await cap_response.json()
                            print(f"  ✓ CAPIVIX BTC index accessible: {cap_data.get('value', 'N/A')}")
                        elif cap_response.status == 403:
                            error_text = await cap_response.text()
                            print(f"  ⚠ CAPIVIX index not accessible (403)")
                            print(f"     Error: {error_text[:200]}")
                            print(f"     Will use alternative volatility measures")
                        elif cap_response.status == 404:
                            print(f"  ⚠ CAPIVIX index not found (404)")
                            print(f"     Will use alternative volatility measures")

                    return True
                elif response.status == 403:
                    error_text = await response.text()
                    print(f"  ❌ CoinAPI returned 403 Forbidden")
                    print(f"     Error: {error_text[:200]}")
                    print(f"     Possible causes:")
                    print(f"     1. API key only valid for market data (not indexes)")
                    print(f"     2. API key not activated yet (check email)")
                    print(f"     3. IP not whitelisted (if you set IP restrictions)")
                    return False
                elif response.status == 401:
                    print(f"  ❌ CoinAPI returned 401 Unauthorized - Invalid API key")
                    return False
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

        # Strip any whitespace from key
        api_key = settings.FRED_API_KEY.strip()

        # Check key format
        if len(api_key) != 32:
            print(f"  ❌ FRED_API_KEY must be exactly 32 characters (found {len(api_key)})")
            print(f"     Check for extra spaces or newlines in .env file")
            print(f"     Key should look like: a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6")
            return False

        if not api_key.isalnum():
            print(f"  ❌ FRED_API_KEY must be alphanumeric only")
            print(f"     Found invalid characters")
            return False

        # Use requests library for simple test
        from fredapi import Fred
        fred = Fred(api_key=api_key)

        # Test with a simple series
        data = fred.get_series('GDP', observation_start='2023-01-01', observation_end='2023-12-31')

        if data is not None and len(data) > 0:
            print(f"  ✓ FRED API working (fetched {len(data)} GDP observations)")
            return True
        else:
            print("  ❌ FRED API returned no data")
            return False
    except Exception as e:
        error_msg = str(e)
        print(f"  ❌ FRED API failed: {error_msg}")
        if "32 character" in error_msg or "api_key" in error_msg.lower():
            print(f"     Your FRED_API_KEY in .env has formatting issues:")
            print(f"     1. Check there are no spaces before or after the key")
            print(f"     2. Key should be exactly 32 characters")
            print(f"     3. No quotes around the key")
            print(f"     Example: FRED_API_KEY=abcd1234efgh5678ijkl9012mnop3456")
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
    print("\n" + "="*50)
    print("  API Verification - Enhanced")
    print("="*50 + "\n")

    results = {
        "Anthropic": await verify_anthropic(),
        "CoinAPI": await verify_coinapi(),
        "FRED": await verify_fred(),
        "RSS Feeds": await verify_rss_feeds(),
        "Aster DEX": await verify_aster()
    }

    print("\n" + "="*50)
    print("  Summary")
    print("="*50 + "\n")

    for service, success in results.items():
        status = "✓" if success else "❌"
        print(f"{status} {service}")

    critical_services = ["FRED", "RSS Feeds"]
    critical_ok = all(results[s] for s in critical_services if s in results)

    print()
    if all(results.values()):
        print("✅ All API verifications passed!")
        print("   Ready to begin Phase 1 development!")
    elif critical_ok:
        print("⚠ Critical services working, optional services need attention")
        print("  Critical: FRED, RSS Feeds ✓")
        print("  Optional: CoinAPI, Anthropic, Aster DEX")
        print()
        print("  You can proceed with Phase 1, but add missing keys later")
    else:
        print("❌ Critical services failing - please fix before proceeding")
        print()
        print("  Required for Phase 1:")
        for service in critical_services:
            status = "✓" if results.get(service) else "❌"
            print(f"  {status} {service}")

    print()
    return 0 if all(results.values()) else 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
