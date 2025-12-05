"""Raw test of CoinAPI to see exact request/response."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from config.settings import settings
import requests

print("\n" + "="*70)
print("  CoinAPI Raw Test - Using requests library")
print("="*70 + "\n")

api_key = settings.COINAPI_API_KEY.strip()
print(f"API Key: {api_key[:8]}...{api_key[-8:]}")
print(f"API Key length: {len(api_key)} characters")
print()

# Test 1: List indexes
print("Test 1: List all indexes")
print("-" * 70)
# NOTE: Indexes API uses different base URL than market data API
url1 = "https://rest-api.indexes.coinapi.io/v1/indexes"
headers = {"X-CoinAPI-Key": api_key}

print(f"URL: {url1}")
print(f"Headers: {headers}")
print()

try:
    response1 = requests.get(url1, headers=headers, timeout=10)
    print(f"Status Code: {response1.status_code}")
    print(f"Response Headers: {dict(response1.headers)}")

    if response1.status_code == 200:
        data = response1.json()
        print(f"✓ Success! Found {len(data)} indexes")

        # Look for CAPIVIX
        capivix_indexes = [idx for idx in data if 'CAPIVIX' in str(idx)]
        if capivix_indexes:
            print(f"\nCAPIVIX indexes found:")
            for idx in capivix_indexes[:5]:
                print(f"  {idx}")
        else:
            print(f"\nFirst 3 indexes:")
            for idx in data[:3]:
                print(f"  {idx}")
    else:
        print(f"❌ Failed!")
        print(f"Response text: {response1.text[:500]}")
except Exception as e:
    print(f"❌ Error: {e}")

print("\n")

# Test 2: CAPIVIX specific
print("Test 2: Get CAPIVIX BTC current value")
print("-" * 70)
url2 = "https://rest-api.indexes.coinapi.io/v1/indexes/IDX_CAPIVIX_BTC_USD/current"

print(f"URL: {url2}")
print(f"Headers: {headers}")
print()

try:
    response2 = requests.get(url2, headers=headers, timeout=10)
    print(f"Status Code: {response2.status_code}")
    print(f"Response Headers: {dict(response2.headers)}")

    if response2.status_code == 200:
        data = response2.json()
        print(f"✓ Success!")
        print(f"Response: {data}")
    else:
        print(f"❌ Failed!")
        print(f"Response text: {response2.text[:500]}")
except Exception as e:
    print(f"❌ Error: {e}")

print("\n" + "="*70)
print("  Test Complete")
print("="*70 + "\n")

print("To test with curl, run this command:")
print(f'curl -H "X-CoinAPI-Key: {api_key}" "https://rest-api.indexes.coinapi.io/v1/indexes"')
print()
print("Or for CAPIVIX:")
print(f'curl -H "X-CoinAPI-Key: {api_key}" "https://rest-api.indexes.coinapi.io/v1/indexes/IDX_CAPIVIX_BTC_USD/current"')
print()
