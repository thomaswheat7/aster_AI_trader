# User Action Items - Required Before Phase 1

## Immediate Tasks (Before Development Continues)

### 1. Run Setup Script ⚙️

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

**Expected Duration:** 5-10 minutes (depending on download speed)

---

### 2. Configure API Keys 🔑

Open `.env` file and fill in your API keys:

#### Required Keys:

**Anthropic (AI):**
- Get key: https://console.anthropic.com/
- Add to `.env`:
  ```
  ANTHROPIC_API_KEY=sk-ant-api03-...
  ```

**Aster DEX (Trading):**
- Get keys: https://www.asterdex.com/
- Add to `.env`:
  ```
  ASTER_API_KEY=your_key_here
  ASTER_API_SECRET=your_secret_here
  ```

**CoinAPI (Volatility Data):**
- Get key: https://www.coinapi.io/pricing
- Free tier: 100 requests/day
- Add to `.env`:
  ```
  COINAPI_API_KEY=your_key_here
  ```

**FRED (Economic Data):**
- Get key: https://fred.stlouisfed.org/docs/api/api_key.html
- Free tier: 120,000 requests/day
- Add to `.env`:
  ```
  FRED_API_KEY=your_key_here
  ```

#### Optional Keys:

**Telegram (Notifications):**
- Create bot: https://core.telegram.org/bots#how-do-i-create-a-bot
- Get chat ID: Message @userinfobot
- Add to `.env`:
  ```
  TELEGRAM_BOT_TOKEN=your_token_here
  TELEGRAM_CHAT_ID=your_chat_id_here
  ```

---

### 3. Verify API Connections ✅

Run verification script:
```bash
python verify_apis.py
```

**Expected Output:**
```
=== API Verification ===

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

=== Summary ===

✓ Anthropic
✓ CoinAPI
✓ FRED
✓ RSS Feeds
✓ Aster DEX

✓ All API verifications passed!
```

**If any fail:**
- Check API key is correct in `.env`
- Verify API key has proper permissions
- Check internet connectivity
- Review `logs/system.log` for details

---

### 4. Review Configuration (Optional) 📝

Review and adjust if needed:

**AI Thresholds** (`config/thresholds.py`):
- Price movement thresholds
- News sentiment thresholds
- Position sizing multipliers

**RSS Sources** (`config/rss_sources.py`):
- Add/remove news sources
- Adjust priority levels

**Economic Releases** (`config/economic_releases.py`):
- Add/remove tracked releases
- Adjust blackout periods

**Trading Settings** (`.env`):
```env
MAX_POSITION_PCT=0.10        # 10% max position size
MAX_DRAWDOWN_PCT=0.12        # 12% max drawdown
ENABLE_LIVE_TRADING=false    # Keep false for development
MONTHLY_AI_BUDGET_USD=50.00  # AI cost tracking
```

---

## Checklist

Before proceeding to Phase 1, verify:

- [ ] `setup.bat` (or `setup.sh`) ran successfully
- [ ] Virtual environment created in `venv/` directory
- [ ] All dependencies installed (no errors)
- [ ] SQLite databases initialized (4 .db files in `data/`)
- [ ] `.env` file exists and contains all required API keys
- [ ] `verify_apis.py` shows all green checkmarks
- [ ] No errors in `logs/system.log`

---

## What Happens Next

Once all items above are complete:

### Ready for Phase 1: Data Layer Implementation

**Phase 1A:** Aster DEX Client (REST + WebSocket)
- Build authenticated REST client
- Implement WebSocket handler
- Fetch OHLCV data
- Fetch funding rates

**Phase 1B:** CoinAPI Integration
- Fetch CAPIVIX volatility index
- Implement caching

**Phase 1C:** FRED Integration
- Fetch economic calendar
- Track high-impact releases

**Phase 1D:** RSS News Fetcher
- Aggregate 4 news sources
- Deduplicate articles

**Phase 1E:** News Processor
- Classify with Haiku AI
- Detect escalation triggers

**Phase 1F:** Database Layer
- Persist all data to SQLite

**Estimated Timeline:** 5 days

---

## Need Help?

**Common Issues:**

1. **"Python not found"**
   - Install Python 3.11+: https://www.python.org/downloads/

2. **"pip install failed"**
   - Upgrade pip: `python -m pip install --upgrade pip`
   - Try installing packages individually

3. **"TA-Lib installation failed"** (Windows)
   - Download wheel: https://www.lfd.uci.edu/~gohlke/pythonlibs/#ta-lib
   - Install: `pip install TA_Lib‑0.4.28‑cp311‑cp311‑win_amd64.whl`

4. **"Database permission denied"**
   - Ensure `data/` directory is writable
   - Close any open database connections

**Documentation:**
- Quick Start: `QUICK_START.md`
- Full Architecture: `docs/Architect.md`
- Roadmap: `ROADMAP.md`
- Phase 0 Summary: `PHASE0_COMPLETE.md`

---

**Ready to Continue?**

Once all checkboxes above are complete, development can proceed with Phase 1!
