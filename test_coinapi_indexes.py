"""Test CoinAPI Indexes endpoint specifically to diagnose 403 error."""
import asyncio
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from config.settings import settings
import aiohttp
import json


async def test_coinapi_indexes():
    """Test CoinAPI Indexes API specifically."""
    print("\n" + "="*70)
    print("  CoinAPI Indexes API Test")
    print("="*70 + "\n")

    if not settings.COINAPI_API_KEY:
        print("❌ COINAPI_API_KEY not set in .env")
        return False

    api_key = settings.COINAPI_API_KEY.strip()
    print(f"API Key (first 8 chars): {api_key[:8]}...")
    print(f"API Key length: {len(api_key)} characters")
    print()

    headers = {"X-CoinAPI-Key": api_key}

    async with aiohttp.ClientSession() as session:
        # Test 1: List all available indexes
        print("Test 1: List all available indexes")
        print("-" * 70)
        # NOTE: Indexes API uses different base URL than market data API
        list_url = "https://rest-api.indexes.coinapi.io/v1/indexes"
        print(f"URL: {list_url}")
        print()

        try:
            async with session.get(list_url, headers=headers, timeout=10) as response:
                print(f"Status: {response.status}")

                if response.status == 200:
                    data = await response.json()
                    print(f"✓ Success! Found {len(data)} indexes")

                    # Look for CAPIVIX indexes
                    capivix_indexes = [idx for idx in data if 'CAPIVIX' in idx.get('index_id', '')]
                    if capivix_indexes:
                        print(f"\nFound {len(capivix_indexes)} CAPIVIX indexes:")
                        for idx in capivix_indexes[:5]:  # Show first 5
                            print(f"  - {idx.get('index_id', 'N/A')}")
                    else:
                        print("\n⚠ No CAPIVIX indexes found in your plan")
                        print("  Showing first 5 available indexes instead:")
                        for idx in data[:5]:
                            print(f"  - {idx.get('index_id', 'N/A')}")
                else:
                    error_text = await response.text()
                    print(f"❌ Failed with status {response.status}")
                    print(f"Error: {error_text[:500]}")
                    return False
        except Exception as e:
            print(f"❌ Error: {e}")
            return False

        print("\n")

        # Test 2: Try to access CAPIVIX BTC index directly
        print("Test 2: Access CAPIVIX BTC index directly")
        print("-" * 70)
        capivix_url = "https://rest-api.indexes.coinapi.io/v1/indexes/IDX_CAPIVIX_BTC_USD/current"
        print(f"URL: {capivix_url}")
        print()

        try:
            async with session.get(capivix_url, headers=headers, timeout=10) as response:
                print(f"Status: {response.status}")

                if response.status == 200:
                    data = await response.json()
                    print(f"✓ Success! CAPIVIX BTC value: {data.get('value', 'N/A')}")
                    print(f"  Time: {data.get('time', 'N/A')}")
                    print(f"  Full response:")
                    print(f"  {json.dumps(data, indent=2)}")
                elif response.status == 403:
                    error_text = await response.text()
                    print(f"❌ 403 Forbidden - CAPIVIX not available on your plan")
                    print(f"\nError details:")
                    print(f"{error_text[:500]}")
                    print(f"\n💡 SOLUTION:")
                    print(f"  CoinAPI free tier may not include CAPIVIX index.")
                    print(f"  Your email showed market data calls are working,")
                    print(f"  which means your API key is valid!")
                    print(f"\n  Options:")
                    print(f"  1. Upgrade CoinAPI plan to include indexes")
                    print(f"  2. Use ATR volatility from price data (recommended)")
                    print(f"  3. Use alternative volatility proxy from market data")
                elif response.status == 401:
                    print(f"❌ 401 Unauthorized - Invalid API key")
                else:
                    error_text = await response.text()
                    print(f"❌ Failed with status {response.status}")
                    print(f"Error: {error_text[:500]}")
        except Exception as e:
            print(f"❌ Error: {e}")

    print("\n" + "="*70)
    print("  Summary")
    print("="*70)
    print()
    print("✓ If Test 1 succeeded: Your API key is valid for indexes")
    print("✓ If Test 2 succeeded: CAPIVIX BTC index is accessible")
    print("⚠ If Test 2 failed with 403: CAPIVIX may require upgrade")
    print("⚠ If Test 2 failed with 404: Index ID might be wrong")
    print()
    print("Next steps:")
    print("1. If both tests passed: All set! Run verify_apis_v2.py")
    print("2. If Test 2 failed: We can use ATR volatility as fallback")
    print()
    print("="*70 + "\n")

    return True


if __name__ == "__main__":
    asyncio.run(test_coinapi_indexes())
