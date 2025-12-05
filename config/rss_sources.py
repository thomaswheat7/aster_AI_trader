"""RSS news source configuration."""
from typing import List, Dict

RSS_SOURCES: List[Dict] = [
    {
        "name": "cointelegraph",
        "url": "https://cointelegraph.com/rss",
        "priority": 1,
        "poll_interval_seconds": 300,
        "enabled": True,
        "timeout_seconds": 10
    },
    {
        "name": "coindesk",
        "url": "https://www.coindesk.com/arc/outboundfeeds/rss/",
        "priority": 1,
        "poll_interval_seconds": 300,
        "enabled": True,
        "timeout_seconds": 10
    },
    {
        "name": "decrypt",
        "url": "https://decrypt.co/feed",
        "priority": 2,
        "poll_interval_seconds": 300,
        "enabled": True,
        "timeout_seconds": 10
    },
    {
        "name": "theblock",
        "url": "https://www.theblock.co/rss.xml",
        "priority": 1,
        "poll_interval_seconds": 300,
        "enabled": True,
        "timeout_seconds": 10
    }
]

# Assets to filter for
TRACKED_ASSETS = [
    "BTC", "BITCOIN",
    "ETH", "ETHEREUM",
    "SOL", "SOLANA",
    "BNB", "BINANCE",
    "ZEC", "ZCASH",
    "ASTER"
]

# Asset aliases for better matching
ASSET_ALIASES = {
    "BTC": ["BITCOIN", "BTCUSD", "BTCUSDT"],
    "ETH": ["ETHEREUM", "ETHUSD", "ETHUSDT"],
    "SOL": ["SOLANA", "SOLUSD", "SOLUSDT"],
    "BNB": ["BINANCE COIN", "BNBUSD", "BNBUSDT"],
    "ZEC": ["ZCASH", "ZECUSD", "ZECUSDT"],
    "ASTER": ["ASTERDEX"]
}
