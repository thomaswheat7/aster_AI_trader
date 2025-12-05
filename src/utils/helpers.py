"""Helper utility functions."""
import hashlib
import json
from datetime import datetime, timezone
from typing import Any, Dict
from pathlib import Path


def compute_url_hash(url: str) -> str:
    """Compute SHA256 hash of URL for deduplication."""
    return hashlib.sha256(url.encode()).hexdigest()


def utc_now() -> datetime:
    """Get current UTC datetime."""
    return datetime.now(timezone.utc)


def to_utc(dt: datetime) -> datetime:
    """Convert datetime to UTC."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def serialize_datetime(obj: Any) -> str:
    """JSON serializer for datetime objects."""
    if isinstance(obj, datetime):
        return obj.isoformat()
    raise TypeError(f"Type {type(obj)} not serializable")


async def atomic_write_json(path: Path, data: Dict):
    """
    Atomically write JSON to file.

    Uses temp file + rename pattern for atomic writes.
    """
    import aiofiles
    import os

    temp_path = Path(str(path) + ".tmp")

    # Write to temp file
    async with aiofiles.open(temp_path, 'w') as f:
        await f.write(json.dumps(data, indent=2, default=serialize_datetime))

    # Atomic rename
    os.replace(temp_path, path)


async def read_json(path: Path) -> Dict:
    """Read JSON from file."""
    import aiofiles

    if not path.exists():
        return {}

    async with aiofiles.open(path, 'r') as f:
        content = await f.read()
        return json.loads(content) if content else {}


def calculate_percentage_change(old_value: float, new_value: float) -> float:
    """Calculate percentage change between two values."""
    if old_value == 0:
        return 0.0
    return ((new_value - old_value) / old_value) * 100


def title_similarity(title1: str, title2: str) -> float:
    """
    Calculate similarity ratio between two titles.

    Uses SequenceMatcher for fuzzy matching.
    """
    from difflib import SequenceMatcher
    return SequenceMatcher(None, title1.lower(), title2.lower()).ratio()


def extract_assets_from_text(text: str, tracked_assets: list) -> list:
    """
    Extract mentioned assets from text.

    Args:
        text: Text to search
        tracked_assets: List of asset symbols to look for

    Returns:
        List of found asset symbols
    """
    text_upper = text.upper()
    found = []

    for asset in tracked_assets:
        if asset.upper() in text_upper:
            found.append(asset)

    return list(set(found))  # Deduplicate
