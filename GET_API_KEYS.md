# How to Get API Keys 🔑

Your verification showed:
- ✅ RSS Feeds working (no keys needed)
- ✅ Aster DEX reachable
- ❌ Need to configure: Anthropic, CoinAPI, FRED

Here's how to get each one:

---

## 1. Anthropic API (Claude AI) - REQUIRED

**What it's for:** AI-powered news sentiment analysis and market forecasting

**Cost:** Pay-as-you-go (estimated $35-50/month for this project)

### Steps:

1. **Sign up:** https://console.anthropic.com/
2. **Add payment method** (credit card required)
3. **Create API key:**
   - Click "API Keys" in left sidebar
   - Click "Create Key"
   - Copy the key (starts with `sk-ant-api03-...`)
   - **Save it immediately** - you won't see it again!

4. **Add to `.env`:**
   ```env
   ANTHROPIC_API_KEY=sk-ant-api03-your_actual_key_here
   ```

### Current Models We'll Use:
- `claude-3-5-haiku-20241022` - Fast, cheap news classification ($0.25/million tokens)
- `claude-3-5-sonnet-20241022` - Tactical adjustments ($3/million tokens)
- `claude-opus-4-20250514` - Strategic forecasting ($15/million tokens)

---

## 2. CoinAPI - REQUIRED

**What it's for:** CAPIVIX volatility index (measures market fear/greed)

**Cost:**
- **Free tier:** 100 requests/day (good for testing)
- **Starter plan:** $79/month, 100,000 requests/day (for production)

### Steps:

1. **Sign up:** https://www.coinapi.io/pricing
2. **Choose Free plan** (for now - you can upgrade later)
3. **Verify email**
4. **Get API key:**
   - Dashboard → API Keys
   - Copy your key (looks like: `73034021-THIS-IS-SAMPLE-KEY`)

5. **Add to `.env`:**
   ```env
   COINAPI_API_KEY=your_actual_coinapi_key_here
   ```

### Free Tier Limits:
- 100 requests per day
- We'll make ~1 request every 30 minutes = 48/day ✅

---

## 3. FRED API - REQUIRED

**What it's for:** Economic calendar (NFP, CPI, FOMC announcements)

**Cost:** **FREE!** 🎉 (120,000 requests/day)

### Steps:

1. **Create account:** https://fred.stlouisfed.org/
2. **Request API key:**
   - Go to: https://fredapi.stlouisfed.org/api_key.html
   - Or: My Account → API Keys → Request API Key
3. **Fill out form:**
   - Purpose: "Cryptocurrency trading research"
   - Email will arrive instantly

4. **Add to `.env`:**
   ```env
   FRED_API_KEY=your_32_character_key_here
   ```

**Important:** FRED key is exactly 32 characters (lowercase letters and numbers only)

---

## 4. Aster DEX API - OPTIONAL (for now)

**What it's for:** Actual trading (long/short crypto futures)

**Status:** ✅ Already reachable (no key needed for basic connectivity)

### When You're Ready to Trade:

1. **Sign up:** https://www.asterdex.com/
2. **Complete KYC** (identity verification)
3. **Generate API keys:**
   - Settings → API Management
   - Create new API key pair
   - **Enable Futures Trading** permission
   - Save both: API Key + Secret Key

4. **Add to `.env`:**
   ```env
   ASTER_API_KEY=your_api_key_here
   ASTER_API_SECRET=your_secret_key_here
   ```

**Note:** Don't add these until you're ready to paper trade!

---

## 5. Telegram Bot - OPTIONAL

**What it's for:** Real-time notifications (trade alerts, errors, daily summaries)

**Cost:** FREE

### Steps:

1. **Open Telegram** (mobile or desktop)
2. **Create bot:**
   - Search for `@BotFather`
   - Send: `/newbot`
   - Follow prompts (choose a name)
   - Copy the token (looks like: `123456789:ABCdefGHIjklMNOpqrsTUVwxyz`)

3. **Get your Chat ID:**
   - Search for `@userinfobot`
   - Send: `/start`
   - Copy your ID (looks like: `123456789`)

4. **Add to `.env`:**
   ```env
   TELEGRAM_BOT_TOKEN=123456789:ABCdefGHIjklMNOpqrsTUVwxyz
   TELEGRAM_CHAT_ID=123456789
   ```

---

## Your `.env` File Should Look Like This:

```env
# Exchange (optional for now)
ASTER_API_KEY=
ASTER_API_SECRET=

# AI (REQUIRED)
ANTHROPIC_API_KEY=sk-ant-api03-YOUR_ACTUAL_KEY

# Data Sources (REQUIRED)
COINAPI_API_KEY=YOUR_ACTUAL_KEY
FRED_API_KEY=YOUR_32_CHAR_KEY

# Notifications (optional)
TELEGRAM_BOT_TOKEN=
TELEGRAM_CHAT_ID=

# System Configuration
ENVIRONMENT=development
LOG_LEVEL=INFO
MAX_POSITION_PCT=0.10
MAX_DRAWDOWN_PCT=0.12
ENABLE_LIVE_TRADING=false
MONTHLY_AI_BUDGET_USD=50.00
```

---

## Testing After Adding Keys

After adding any key, test it:

```bash
run_verify.bat
```

You should see:
```
✓ Anthropic API working
✓ CoinAPI working
✓ FRED API working
✓ RSS Feeds
✓ Aster DEX reachable
```

---

## Priority Order

For development to proceed, you need **at minimum**:

### Phase 1 (Data Layer) - Need Now:
1. ✅ **FRED API** - Economic calendar
2. ⚠️ **CoinAPI** - Volatility data (can use free tier)
3. ⚠️ **Anthropic** - News classification (can skip initially)

### Phase 2 (Intelligence) - Need Later:
1. ✅ **Anthropic** - All three AI tiers

### Phase 3 (Execution) - Need Much Later:
1. ✅ **Aster DEX** - Actual trading

---

## Cost Summary

| Service | Free Tier | Paid Tier | Our Usage |
|---------|-----------|-----------|-----------|
| **FRED** | ✅ Unlimited | N/A | FREE |
| **RSS Feeds** | ✅ Unlimited | N/A | FREE |
| **CoinAPI** | 100 req/day | $79/month | 48 req/day (FREE works!) |
| **Anthropic** | $5 credit | Pay-as-you-go | ~$35-50/month |
| **Telegram** | ✅ Unlimited | N/A | FREE |
| **Aster DEX** | N/A | Trade fees | Only when trading |

**Total for Development:** $0-5/month (using free tiers)
**Total for Production:** $65-95/month

---

## Tips

1. **Start with free tiers** - Test everything before paying
2. **FRED is instant** - Key arrives in email immediately
3. **CoinAPI free tier is enough** - 100 requests/day works for development
4. **Set Anthropic spend limit** - Console → Billing → Set monthly budget ($50)
5. **Keep keys secret** - Never commit `.env` to git
6. **Use test keys first** - If available (Anthropic doesn't have test keys)

---

## Next Steps

1. Get FRED API key (5 minutes, free, instant)
2. Get CoinAPI key (5 minutes, free tier)
3. Get Anthropic key (5 minutes, $5 credit to start)
4. Add all keys to `.env`
5. Run `run_verify.bat`
6. When all show ✅, we're ready for Phase 1!

---

**Questions?** Check `TROUBLESHOOTING.md` or the verification output for specific error messages.
