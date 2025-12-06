"""
FRED Economic Calendar Client

Provides access to economic data releases from the Federal Reserve Economic Data (FRED).
Tracks high-impact releases (NFP, CPI, GDP, FOMC) for AI context and regime awareness.

Key Features:
- Upcoming release calendar (next 24-48 hours)
- Recent releases (last 7 days)
- High-impact release tracking
- Time-until-release calculations
- Data caching to minimize API calls
"""

import aiohttp
import asyncio
import time
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
import json

from config.settings import settings
from src.utils.logger import get_logger

logger = get_logger(__name__)


class FREDClient:
    """Async REST client for FRED economic data releases."""

    BASE_URL = "https://api.stlouisfed.org/fred"

    # High-impact releases to track (release_id: metadata)
    HIGH_IMPACT_RELEASES = {
        10: {
            "name": "Employment Situation (NFP)",
            "frequency": "Monthly",
            "impact": "HIGH",
            "description": "Nonfarm payrolls, unemployment rate"
        },
        21: {
            "name": "Consumer Price Index (CPI)",
            "frequency": "Monthly",
            "impact": "HIGH",
            "description": "Inflation measure"
        },
        53: {
            "name": "Gross Domestic Product (GDP)",
            "frequency": "Quarterly",
            "impact": "HIGH",
            "description": "Economic growth measure"
        },
        18: {
            "name": "FOMC Statement",
            "frequency": "8x/year",
            "impact": "EXTREME",
            "description": "Federal Reserve policy decision"
        },
        46: {
            "name": "Producer Price Index (PPI)",
            "frequency": "Monthly",
            "impact": "MEDIUM",
            "description": "Wholesale inflation"
        },
        52: {
            "name": "Advance Economic Indicators",
            "frequency": "Monthly",
            "impact": "MEDIUM",
            "description": "Forward-looking indicators"
        },
        49: {
            "name": "Retail Sales",
            "frequency": "Monthly",
            "impact": "MEDIUM",
            "description": "Consumer spending"
        }
    }

    def __init__(self, api_key: Optional[str] = None, cache_ttl: int = 3600):
        """
        Initialize FRED client.

        Args:
            api_key: FRED API key (defaults to settings.FRED_API_KEY)
            cache_ttl: Cache time-to-live in seconds (default 3600 = 1 hour)
        """
        self.api_key = api_key or settings.FRED_API_KEY
        self.session: Optional[aiohttp.ClientSession] = None
        self.cache_ttl = cache_ttl

        # Data cache with timestamps
        self._cache: Dict[str, Dict[str, Any]] = {}

    async def __aenter__(self):
        """Context manager entry."""
        self.session = aiohttp.ClientSession()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        if self.session:
            await self.session.close()

    def _is_cache_valid(self, cache_key: str) -> bool:
        """
        Check if cached data is still valid.

        Args:
            cache_key: Cache key identifier

        Returns:
            True if cache is valid and not stale
        """
        if cache_key not in self._cache:
            return False

        cache_entry = self._cache[cache_key]
        cache_time = cache_entry.get('cached_at', 0)
        age = time.time() - cache_time

        return age < self.cache_ttl

    def _get_from_cache(self, cache_key: str) -> Optional[Any]:
        """
        Get data from cache if valid.

        Args:
            cache_key: Cache key identifier

        Returns:
            Cached data or None if not available/stale
        """
        if self._is_cache_valid(cache_key):
            logger.debug(f"Cache hit for {cache_key}")
            return self._cache[cache_key]['data']
        return None

    def _add_to_cache(self, cache_key: str, data: Any):
        """
        Add data to cache.

        Args:
            cache_key: Cache key identifier
            data: Data to cache
        """
        self._cache[cache_key] = {
            'data': data,
            'cached_at': time.time()
        }
        logger.debug(f"Cached {cache_key} (TTL: {self.cache_ttl}s)")

    async def _request(self, endpoint: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Make HTTP request to FRED API.

        Args:
            endpoint: API endpoint path (e.g., "/releases")
            params: Query parameters

        Returns:
            Response JSON

        Raises:
            RuntimeError: On request failures
            ValueError: On API errors
        """
        if not self.session:
            raise RuntimeError("Client not initialized. Use 'async with' context manager.")

        # Add API key and set JSON format
        if params is None:
            params = {}
        params['api_key'] = self.api_key
        params['file_type'] = 'json'

        url = f"{self.BASE_URL}{endpoint}"

        logger.debug(f"FRED request: {url} with params: {params}")

        try:
            async with self.session.get(
                url,
                params=params,
                timeout=aiohttp.ClientTimeout(total=10)
            ) as response:
                response_text = await response.text()

                if response.status == 200:
                    try:
                        data = json.loads(response_text)
                        return data
                    except json.JSONDecodeError:
                        raise ValueError(f"Invalid JSON response: {response_text[:200]}")

                elif response.status == 400:
                    raise ValueError(f"FRED 400 Bad Request - Invalid parameters: {response_text}")

                elif response.status == 403:
                    raise ValueError(
                        f"FRED 403 Forbidden - Check your API key\n"
                        f"URL: {url}"
                    )

                elif response.status == 429:
                    raise ValueError("FRED rate limit exceeded")

                else:
                    raise ValueError(
                        f"FRED Error {response.status}: {response_text[:200]}\n"
                        f"URL: {url}"
                    )

        except aiohttp.ClientError as e:
            raise RuntimeError(f"HTTP request failed for {url}: {e}")

    # ========================================
    # PUBLIC ENDPOINTS
    # ========================================

    async def get_all_releases(self, use_cache: bool = True) -> List[Dict[str, Any]]:
        """
        Get all economic data releases.

        Args:
            use_cache: Whether to use cached data if available

        Returns:
            List of releases with metadata
        """
        cache_key = "all_releases"

        # Check cache first
        if use_cache:
            cached = self._get_from_cache(cache_key)
            if cached:
                return cached

        # Fetch from API
        data = await self._request("/releases")
        releases = data.get('releases', [])

        # Cache the result
        self._add_to_cache(cache_key, releases)
        return releases

    async def get_release_info(self, release_id: int, use_cache: bool = True) -> Dict[str, Any]:
        """
        Get information about a specific release.

        Args:
            release_id: Release ID
            use_cache: Whether to use cached data if available

        Returns:
            Release metadata
        """
        cache_key = f"release_info_{release_id}"

        # Check cache first
        if use_cache:
            cached = self._get_from_cache(cache_key)
            if cached:
                return cached

        # Fetch from API
        data = await self._request("/release", params={"release_id": release_id})
        releases = data.get('releases', [])

        if releases:
            release_info = releases[0]
            # Cache the result
            self._add_to_cache(cache_key, release_info)
            return release_info
        else:
            raise ValueError(f"No information found for release_id {release_id}")

    async def get_release_dates(
        self,
        release_id: int,
        realtime_start: Optional[str] = None,
        realtime_end: Optional[str] = None,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """
        Get release dates for a specific release.

        Args:
            release_id: Release ID
            realtime_start: Start date (YYYY-MM-DD format, optional)
            realtime_end: End date (YYYY-MM-DD format, optional)
            limit: Maximum number of results (default 100)

        Returns:
            List of release dates
        """
        params = {
            "release_id": release_id,
            "limit": limit
        }

        if realtime_start:
            params['realtime_start'] = realtime_start
        if realtime_end:
            params['realtime_end'] = realtime_end

        data = await self._request("/release/dates", params=params)
        return data.get('release_dates', [])

    async def get_all_release_dates(
        self,
        realtime_start: Optional[str] = None,
        realtime_end: Optional[str] = None,
        limit: int = 1000
    ) -> List[Dict[str, Any]]:
        """
        Get release dates for all releases.

        Args:
            realtime_start: Start date (YYYY-MM-DD format, optional)
            realtime_end: End date (YYYY-MM-DD format, optional)
            limit: Maximum number of results (default 1000)

        Returns:
            List of all release dates
        """
        params = {"limit": limit}

        if realtime_start:
            params['realtime_start'] = realtime_start
        if realtime_end:
            params['realtime_end'] = realtime_end

        data = await self._request("/releases/dates", params=params)
        return data.get('release_dates', [])

    # ========================================
    # CONVENIENCE METHODS FOR ECONOMIC CALENDAR
    # ========================================

    async def get_upcoming_releases(
        self,
        hours_ahead: int = 24,
        only_high_impact: bool = True
    ) -> List[Dict[str, Any]]:
        """
        Get upcoming releases in the next N hours.

        Args:
            hours_ahead: How many hours ahead to look (default 24)
            only_high_impact: Only return high-impact releases (default True)

        Returns:
            List of upcoming releases with metadata
        """
        now = datetime.utcnow()
        end_time = now + timedelta(hours=hours_ahead)

        # Format dates for API
        start_date = now.strftime('%Y-%m-%d')
        end_date = end_time.strftime('%Y-%m-%d')

        # Get all release dates in range
        all_dates = await self.get_all_release_dates(
            realtime_start=start_date,
            realtime_end=end_date
        )

        # Filter and enrich
        upcoming = []
        for release_date in all_dates:
            release_id = release_date.get('release_id')
            date_str = release_date.get('date')

            # Parse date
            try:
                release_dt = datetime.strptime(date_str, '%Y-%m-%d')
            except (ValueError, TypeError):
                continue

            # Check if in future and within time window
            if release_dt < now or release_dt > end_time:
                continue

            # Filter by impact if requested
            if only_high_impact and release_id not in self.HIGH_IMPACT_RELEASES:
                continue

            # Calculate hours until release
            hours_until = (release_dt - now).total_seconds() / 3600

            # Add metadata
            release_metadata = self.HIGH_IMPACT_RELEASES.get(release_id, {})

            upcoming.append({
                "release_id": release_id,
                "name": release_metadata.get("name", f"Release {release_id}"),
                "scheduled_time": date_str,
                "impact": release_metadata.get("impact", "UNKNOWN"),
                "hours_until": round(hours_until, 1),
                "frequency": release_metadata.get("frequency", "Unknown"),
                "description": release_metadata.get("description", "")
            })

        # Sort by time until release
        upcoming.sort(key=lambda x: x['hours_until'])

        return upcoming

    async def get_recent_releases(
        self,
        days_back: int = 7,
        only_high_impact: bool = True
    ) -> List[Dict[str, Any]]:
        """
        Get recent releases from the last N days.

        Args:
            days_back: How many days to look back (default 7)
            only_high_impact: Only return high-impact releases (default True)

        Returns:
            List of recent releases with metadata
        """
        now = datetime.utcnow()
        start_time = now - timedelta(days=days_back)

        # Format dates for API
        start_date = start_time.strftime('%Y-%m-%d')
        end_date = now.strftime('%Y-%m-%d')

        # Get all release dates in range
        all_dates = await self.get_all_release_dates(
            realtime_start=start_date,
            realtime_end=end_date
        )

        # Filter and enrich
        recent = []
        for release_date in all_dates:
            release_id = release_date.get('release_id')
            date_str = release_date.get('date')

            # Parse date
            try:
                release_dt = datetime.strptime(date_str, '%Y-%m-%d')
            except (ValueError, TypeError):
                continue

            # Check if in past and within time window
            if release_dt > now or release_dt < start_time:
                continue

            # Filter by impact if requested
            if only_high_impact and release_id not in self.HIGH_IMPACT_RELEASES:
                continue

            # Calculate days ago
            days_ago = (now - release_dt).days

            # Add metadata
            release_metadata = self.HIGH_IMPACT_RELEASES.get(release_id, {})

            recent.append({
                "release_id": release_id,
                "name": release_metadata.get("name", f"Release {release_id}"),
                "released_at": date_str,
                "impact": release_metadata.get("impact", "UNKNOWN"),
                "days_ago": days_ago,
                "frequency": release_metadata.get("frequency", "Unknown"),
                "description": release_metadata.get("description", "")
            })

        # Sort by most recent first
        recent.sort(key=lambda x: x['days_ago'])

        return recent

    async def get_calendar_summary(
        self,
        hours_ahead: int = 24,
        days_back: int = 7
    ) -> Dict[str, Any]:
        """
        Get comprehensive economic calendar summary.

        Args:
            hours_ahead: Hours to look ahead for upcoming releases
            days_back: Days to look back for recent releases

        Returns:
            Dictionary with upcoming and recent releases
        """
        # Fetch both in parallel
        upcoming_task = self.get_upcoming_releases(hours_ahead=hours_ahead)
        recent_task = self.get_recent_releases(days_back=days_back)

        upcoming, recent = await asyncio.gather(upcoming_task, recent_task)

        return {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "upcoming_releases": upcoming,
            "recent_releases": recent,
            "next_24h_count": len(upcoming),
            "has_extreme_impact": any(r['impact'] == 'EXTREME' for r in upcoming)
        }

    def clear_cache(self, cache_key: Optional[str] = None):
        """
        Clear cache.

        Args:
            cache_key: Specific key to clear (clears all if None)
        """
        if cache_key:
            self._cache.pop(cache_key, None)
            logger.debug(f"Cleared cache for {cache_key}")
        else:
            self._cache.clear()
            logger.debug("Cleared all cache")

    def get_cache_stats(self) -> Dict[str, Any]:
        """
        Get cache statistics.

        Returns:
            Dictionary with cache stats
        """
        return {
            "cached_items": list(self._cache.keys()),
            "cache_count": len(self._cache),
            "cache_ttl": self.cache_ttl,
            "ages": {
                key: round(time.time() - entry['cached_at'], 2)
                for key, entry in self._cache.items()
            }
        }
