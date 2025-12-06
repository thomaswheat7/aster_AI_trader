"""
FRED Economic Calendar Test

Tests the FRED client for economic calendar integration:
- Fetching all releases
- High-impact release tracking
- Upcoming releases (next 24-48 hours)
- Recent releases (last 7 days)
- Calendar summary
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from src.data.fred_client import FREDClient
from datetime import datetime


async def test_fred_client():
    """Test FRED economic calendar client."""
    print("\n" + "="*70)
    print("  FRED ECONOMIC CALENDAR TEST")
    print("="*70 + "\n")

    async with FREDClient(cache_ttl=60) as client:
        # Test 1: Get all releases
        print("Test 1: Get All Releases")
        print("-" * 70)
        try:
            releases = await client.get_all_releases(use_cache=False)
            print(f"✓ Total releases available: {len(releases)}")

            # Show first 3 releases
            if releases:
                print(f"\nFirst 3 releases:")
                for i, release in enumerate(releases[:3], 1):
                    print(f"  {i}. {release.get('name')} (ID: {release.get('id')})")
        except Exception as e:
            print(f"✗ Error: {e}")

        # Test 2: Get high-impact release info
        print("\n\nTest 2: High-Impact Releases Info")
        print("-" * 70)
        print(f"Tracking {len(client.HIGH_IMPACT_RELEASES)} high-impact releases:\n")

        for release_id, metadata in client.HIGH_IMPACT_RELEASES.items():
            print(f"  • {metadata['name']} (ID: {release_id})")
            print(f"    Impact: {metadata['impact']} | Frequency: {metadata['frequency']}")
            print(f"    Description: {metadata['description']}\n")

        # Test 3: Get specific release info
        print("\nTest 3: Get Release Info (NFP - Employment Situation)")
        print("-" * 70)
        try:
            nfp_info = await client.get_release_info(release_id=10, use_cache=False)
            print(f"✓ Release Name: {nfp_info.get('name')}")
            print(f"  Release ID: {nfp_info.get('id')}")
            print(f"  Link: {nfp_info.get('link', 'N/A')}")
        except Exception as e:
            print(f"✗ Error: {e}")

        # Test 4: Get upcoming releases (next 48 hours)
        print("\n\nTest 4: Upcoming High-Impact Releases (Next 48 Hours)")
        print("-" * 70)
        try:
            upcoming = await client.get_upcoming_releases(
                hours_ahead=48,
                only_high_impact=True
            )

            if upcoming:
                print(f"✓ Found {len(upcoming)} upcoming high-impact releases:\n")
                for release in upcoming:
                    print(f"  • {release['name']}")
                    print(f"    Scheduled: {release['scheduled_time']}")
                    print(f"    Hours until: {release['hours_until']:.1f}")
                    print(f"    Impact: {release['impact']}")
                    print(f"    Description: {release['description']}\n")
            else:
                print("  ⚠ No high-impact releases scheduled in next 48 hours")
                print("  This is normal - high-impact releases are monthly/quarterly\n")
        except Exception as e:
            print(f"✗ Error: {e}")

        # Test 5: Get recent releases (last 7 days)
        print("\nTest 5: Recent High-Impact Releases (Last 7 Days)")
        print("-" * 70)
        try:
            recent = await client.get_recent_releases(
                days_back=7,
                only_high_impact=True
            )

            if recent:
                print(f"✓ Found {len(recent)} recent high-impact releases:\n")
                for release in recent:
                    print(f"  • {release['name']}")
                    print(f"    Released: {release['released_at']}")
                    print(f"    Days ago: {release['days_ago']}")
                    print(f"    Impact: {release['impact']}")
                    print(f"    Description: {release['description']}\n")
            else:
                print("  ⚠ No high-impact releases in last 7 days")
                print("  This is normal - high-impact releases are monthly/quarterly\n")
        except Exception as e:
            print(f"✗ Error: {e}")

        # Test 6: Get comprehensive calendar summary
        print("\nTest 6: Economic Calendar Summary")
        print("-" * 70)
        try:
            summary = await client.get_calendar_summary(
                hours_ahead=48,
                days_back=14
            )

            print(f"✓ Calendar Summary as of {summary['timestamp']}:\n")
            print(f"  Upcoming releases (next 48h): {summary['next_24h_count']}")
            print(f"  Has EXTREME impact release: {summary['has_extreme_impact']}")
            print(f"  Recent releases (last 14d): {len(summary['recent_releases'])}\n")

            if summary['upcoming_releases']:
                print("  Next upcoming:")
                next_release = summary['upcoming_releases'][0]
                print(f"    • {next_release['name']}")
                print(f"      In {next_release['hours_until']:.1f} hours")
                print(f"      Impact: {next_release['impact']}\n")

            if summary['recent_releases']:
                print("  Most recent:")
                last_release = summary['recent_releases'][0]
                print(f"    • {last_release['name']}")
                print(f"      {last_release['days_ago']} days ago")
                print(f"      Impact: {last_release['impact']}\n")

        except Exception as e:
            print(f"✗ Error: {e}")

        # Test 7: Cache statistics
        print("\nTest 7: Cache Statistics")
        print("-" * 70)
        try:
            cache_stats = client.get_cache_stats()
            print(f"✓ Cache Statistics:")
            print(f"  Cached items: {cache_stats['cache_count']}")
            print(f"  Cache TTL: {cache_stats['cache_ttl']}s")
            print(f"\n  Items in cache:")
            for key, age in cache_stats['ages'].items():
                print(f"    • {key}: {age:.2f}s old")
        except Exception as e:
            print(f"✗ Error: {e}")

    print("\n" + "="*70)
    print("  TEST COMPLETE")
    print("="*70 + "\n")

    print("Summary:")
    print("  If all tests passed, Phase 1C is complete!")
    print("  - FRED API connectivity working")
    print("  - Release tracking operational")
    print("  - Calendar summary functional")
    print("  - High-impact releases identified")
    print()


if __name__ == "__main__":
    asyncio.run(test_fred_client())
