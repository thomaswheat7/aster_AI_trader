# Quick Start Guide

## First Time Setup (5 minutes)

### 1. Install Dependencies

**Windows:**
```bash
cd C:\Users\Treemolo\Desktop\Crypto_Bot
setup.bat
```

**Linux/Mac:**
```bash
cd ~/Crypto_Bot
chmod +x setup.sh
./setup.sh
```

This will:
- Create Python virtual environment
- Install all dependencies
- Initialize SQLite databases
- Create .env from template

### 2. Configure API Keys

Edit `.env` file and add your keys:

```env
# Required for core functionality
ANTHROPIC_API_KEY=sk-ant-...
ASTER_API_KEY=your_key
ASTER_API_SECRET=your_secret

# Required for volatility data
COINAPI_API_KEY=your_key

# Required for economic calendar
FRED_API_KEY=your_key

# Optional (for notifications)
TELEGRAM_BOT_TOKEN=your_token
TELEGRAM_CHAT_ID=your_chat_id
```

### 3. Verify Connections

```bash
python verify_apis.py
```

Expected output:
```
Testing Anthropic API...
  ✓ Anthropic API working (model: claude-haiku-4-5)
Testing CoinAPI...
  ✓ CoinAPI working (CAPIVIX BTC: 45.2)
Testing FRED API...
  ✓ FRED API working (fetched 4 GDP observations)
Testing RSS feeds...
  ✓ cointelegraph: 20 articles
  ✓ coindesk: 25 articles
  ✓ decrypt: 18 articles
  ✓ theblock: 22 articles
Testing Aster DEX connectivity...
  ✓ Aster DEX reachable

✓ All API verifications passed!
```

---

## Development Workflow

### Activate Virtual Environment

**Windows:**
```bash
venv\Scripts\activate
```

**Linux/Mac:**
```bash
source venv/bin/activate
```

### Run Tests
```bash
# All tests
pytest tests/

# Specific test file
pytest tests/unit/test_aster_client.py

# With coverage
pytest --cov=src tests/
```

### Database Management

**Initialize databases:**
```bash
python src/utils/init_databases.py
```

**View database contents:**
```bash
# Using sqlite3
sqlite3 data/market_data.db "SELECT * FROM ohlcv LIMIT 5;"
sqlite3 data/sentiment.db "SELECT * FROM news_items LIMIT 5;"
```

---

## Project Structure Reference

```
Crypto_Bot/
├── config/                     # Configuration files
│   ├── settings.py            # Main settings (reads .env)
│   ├── rss_sources.py         # RSS feed URLs
│   ├── thresholds.py          # AI escalation thresholds
│   └── economic_releases.py   # FRED release tracking
│
├── src/
│   ├── data/                  # Data layer (Phase 1)
│   │   ├── aster_client.py    # Aster DEX REST client
│   │   ├── aster_websocket.py # Aster WebSocket handler
│   │   ├── coinapi_client.py  # CoinAPI CAPIVIX
│   │   ├── fred_client.py     # FRED economic data
│   │   ├── rss_fetcher.py     # RSS aggregation
│   │   ├── news_processor.py  # Haiku classification
│   │   └── database.py        # SQLite manager
│   │
│   ├── intelligence/          # AI layer (Phase 2)
│   │   ├── haiku_scout.py     # Tier 1: Detection
│   │   ├── sonnet_tactician.py# Tier 2: Tactics
│   │   ├── opus_strategist.py # Tier 3: Strategy
│   │   ├── escalation.py      # Escalation coordinator
│   │   ├── context_bridge.py  # State management
│   │   └── prompts/           # AI prompt templates
│   │
│   ├── execution/             # Trading layer (Phase 3)
│   │   ├── aster_adapter.py   # Exchange adapter
│   │   └── risk_manager.py    # Risk management
│   │
│   ├── strategy/              # Freqtrade strategy
│   │   └── HybridStrategy.py  # Main strategy
│   │
│   └── utils/
│       ├── schemas.py         # Pydantic models
│       ├── logger.py          # Logging setup
│       └── helpers.py         # Utilities
│
├── state/                     # Runtime state (gitignored)
│   ├── regime.json           # Current regime
│   ├── daily_activity.json   # Sonnet context
│   └── oracle_memory.json    # Opus memory
│
├── data/                      # SQLite databases (gitignored)
│   ├── market_data.db
│   ├── sentiment.db
│   ├── econ.db
│   └── performance.db
│
└── tests/                     # Test suites
    ├── unit/
    ├── integration/
    └── fixtures/
```

---

## Common Tasks

### Add New RSS Source

Edit `config/rss_sources.py`:
```python
RSS_SOURCES.append({
    "name": "new_source",
    "url": "https://example.com/rss",
    "priority": 2,
    "enabled": True
})
```

### Adjust AI Escalation Thresholds

Edit `config/thresholds.py`:
```python
HAIKU_THRESHOLDS = {
    "price_5m_pct": 2.5,  # Changed from 2.0
    # ...
}
```

### View Logs
```bash
# System logs
tail -f logs/system.log

# Trade logs (after Phase 3)
tail -f logs/trades.log
```

### Manual Database Query
```python
import sqlite3
from config.settings import settings

conn = sqlite3.connect(settings.DB_PATHS["sentiment"])
cursor = conn.cursor()
cursor.execute("SELECT * FROM news_items WHERE urgency='BREAKING'")
print(cursor.fetchall())
```

---

## Troubleshooting

### "ModuleNotFoundError"
```bash
# Ensure virtual environment is activated
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate     # Windows

# Reinstall dependencies
pip install -r requirements.txt
```

### "Database is locked"
```bash
# Close any open database connections
# Databases use WAL mode for better concurrency
```

### "API rate limit exceeded"
- CoinAPI: Free tier is 100 requests/day
- FRED: Free tier is 120,000 requests/day
- Anthropic: Check billing dashboard

### RSS Feed Timeout
- Individual feed timeouts are 10 seconds
- System continues with other feeds if one fails
- Check `logs/system.log` for details

---

## Next Steps After Setup

1. ✅ Setup complete
2. ✅ APIs verified
3. 🔜 **Start Phase 1:** Build Aster DEX client
4. ⏳ Build remaining data layer
5. ⏳ Implement AI tiers
6. ⏳ Paper trading
7. ⏳ Production deployment

See `ROADMAP.md` for detailed phase breakdown.

---

## Getting Help

- **Documentation:** `docs/Architect.md` (full specification)
- **API Docs:** `docs/aster_futures_api.md`
- **Issues:** Check GitHub issues or logs/
- **Logs:** `logs/system.log` for runtime errors
