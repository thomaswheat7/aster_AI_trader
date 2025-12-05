# Claude Code Planning Prompt: Hybrid AI/Crypto Trading System v2.1

## Your Task

You are building a **three-tier AI-powered cryptocurrency futures trading system**. Before writing any code, create a detailed implementation plan that breaks this project into manageable, testable pieces.

---

## System Summary

**What**: A trading system combining:
- **Freqtrade** (Python) for deterministic trade execution
- **Three-tier AI** (Haiku → Sonnet → Opus) for dual market classification
- **Aster DEX** exchange for crypto futures (long/short)
- **FRED/ALFRED** for economic calendar awareness
- **RSS News Feeds + Haiku Sentiment Analysis** for crypto news (cost-optimized alternative to CryptoPanic)
- **CoinAPI** for market volatility and cross market VWAP

**Core Principle**: AI advises, algorithms execute and feed information to the different AI layers. AI tiers modulate confidence and regime; Freqtrade spots trade opportunities and enforces risk management. 

---

## Three-Tier AI Architecture

| Tier | Model | Frequency | Role |
|------|-------|-----------|------|
| **Scout** | Haiku | Every 5 min | Anomaly detection tripwire + **News sentiment classification** |
| **Tactician** | Sonnet | Every 30 min | Confidence adjustments ±0.5 max + News deep dive on escalation |
| **Strategist** | Opus | Every 12 hr (05:00, 17:00 UTC) | Deep analysis, regime setting, self-reflection |

**Escalation Rules**:
- Haiku detects market anomaly → triggers Sonnet
- Haiku classifies BREAKING/HIGH urgency news → triggers Sonnet news deep dive
- Sonnet wants >0.5 adjustment or regime change → escalates to Opus
- Trading suspends during escalation (2 min timeout)

---

## Dual Classification System

**Direction Regime** (market bias):
- BULLISH: Favor longs, buy dips
- BEARISH: Favor shorts, sell rallies
- RANGEBOUND: Mean reversion, fade extremes

**Volatility Regime** (risk environment):
- LOW: Larger size, tighter stops
- MED: Standard parameters
- HIGH: Reduced size, wider stops
- EXTREME: Minimal exposure or flat

These combine to create action profiles (e.g., "BULLISH + HIGH" = cautious longs with wider stops).

---

## Trading Scope

**Exchange**: Aster DEX (`https://fapi.asterdex.com`)
**Pairs**: BTC/USDT, ASTER/USDT, SOL/USDT, BNB/USDT, ZEC/USDT
**Direction**: Long and short (symmetric)
**Timeframe**: 5-minute candles, intraday focus

---

## Key Components to Build

### Data Layer
- **Aster DEX client**: REST + WebSocket (see `aster_futures_api.md`)
  - Base: `https://fapi.asterdex.com`, WS: `wss://fstream.asterdex.com`
  - Auth: HMAC SHA256, API key in `X-MBX-APIKEY` header
  - Handle 24h connection limit, ping/pong every 5 min
- **CoinAPI client**: CAPIVIX volatility index (see `COINAPI_for_indexes.md`)
- **FRED client**: Economic calendar via `fredapi` library
  - Track high-impact releases: NFP, CPI, FOMC, GDP
  - Implement trading blackouts around releases
- **RSS News client**: Multi-source RSS aggregation with Haiku sentiment classification
- **SQLite storage**: market_data.db, performance.db, sentiment.db, econ.db

### News Sentiment System (RSS + Haiku)

**Purpose**: Cost-effective news monitoring (~$3-5/month vs $200/month for CryptoPanic)

**RSS Sources**:
```python
RSS_SOURCES = [
    {"name": "cointelegraph", "url": "https://cointelegraph.com/rss", "priority": 1},
    {"name": "coindesk", "url": "https://www.coindesk.com/arc/outboundfeeds/rss/", "priority": 1},
    {"name": "decrypt", "url": "https://decrypt.co/feed", "priority": 2},
    {"name": "theblock", "url": "https://www.theblock.co/rss.xml", "priority": 1}
]
```

**Pipeline Flow**:
```
RSS Fetch (5 min) → Deduplicate → Filter for assets → Haiku Classification → Store
                                                              │
                                                   ┌─────────┴─────────┐
                                                   │ escalate = true?  │
                                                   └─────────┬─────────┘
                                                        │ YES
                                                        ▼
                                                 Sonnet Deep Dive
```

**Haiku Classification Output** (per article):
```json
{
  "sentiment": -0.85,        // -1.0 to 1.0
  "relevance": 0.95,         // 0.0 to 1.0  
  "urgency": "BREAKING",     // LOW | MEDIUM | HIGH | BREAKING
  "assets": ["BTC", "ETH"],
  "escalate": true,
  "escalation_reason": "Major regulatory action against exchange",
  "one_line_summary": "SEC files emergency motion against major exchange"
}
```

**Escalation Triggers for News**:
- urgency = BREAKING
- urgency = HIGH AND relevance > 0.8
- sentiment < -0.7 AND relevance > 0.6
- sentiment > 0.8 AND relevance > 0.7 (positive catalyst)
- Multiple HIGH urgency articles in 15 min window

### Intelligence Layer
- **Context Bridge**: File-based state management
  - `regime.json` - live state with direction + volatility regimes + news context
  - `daily_activity.json` - Sonnet's update chain + news escalation log
  - `oracle_memory.json` - 10-day Opus prediction history
- **Haiku Scout**: Deterministic thresholds, escalation triggers, econ awareness, **news sentiment classification**
- **Sonnet Tactician**: Confidence adjustments, maintains update chain, **news deep dive on escalation**
- **Opus Strategist**: 12H forecasts, self-reflection, dual regime setting
- **Escalation Coordinator**: State machine, timeout handling

### Execution Layer
- **Aster exchange adapter**: May need custom implementation (check CCXT)
- **HybridStrategy** (Freqtrade IStrategy): Regime-aware entry/exit
- **Risk Manager**: Position limits, drawdown states, circuit breakers, econ blackouts

---

## Logging Architecture

Three layers for AI continuity:

1. **Oracle Memory** (10-day rolling): Opus sees own predictions + outcomes + news impact summary
2. **Daily Activity** (reset daily): Sonnet sees its update chain + Haiku alerts + **news escalation log**
3. **Archive** (permanent): Full history for backtesting

---

## Project Documentation

The `C:\Users\Treemolo\Desktop\Crypto_Bot\docs` folder contains:
- `aster_futures_api.md` - **Complete Aster DEX API documentation (READ THIS)**
- `COINAPI_for_indexes.md` - Volatility index API
- `openapi.json` - CoinAPI OpenAPI spec
- `Preventing_Overfitting_and_Lookahead_Bias.pdf` - Backtesting best practices
- `neuron_networks_for_trading.pdf` - Neural net integration (optional enhancement)
- `FRED_repos directory`: C:\Users\Treemolo\Desktop\Crypto_Bot\docs\FRED_repos  
	- **Mortada/fredapi** probably the best
- `CoinAPI full repo directory`: C:\Users\Treemolo\Desktop\Crypto_Bot\docs\CoinAPI_repos\CoinAPI
	- Search for more information on CoinAPI integration.
- `Architect.md` - **Full architecture spec (READ THIS BEFORE STARTING PLAN)**

---

## Your Planning Deliverable

Create a detailed implementation plan that includes:

### 1. Project Structure
- Directory layout
- File responsibilities
- Dependency list (including `feedparser` for RSS)

### 2. Build Phases
Break into 5-6 phases, each with:
- Clear goal
- Specific tasks
- Validation criteria
- Dependencies on previous phases

### 3. Component Specifications
For each major component:
- Inputs and outputs
- Key interfaces
- Error handling approach
- Testing strategy

**Special attention to**:
- RSS fetcher reliability and error handling
- Haiku news classification prompt engineering
- News escalation logic and Sonnet deep dive
- Deduplication strategy for multi-source RSS

### 4. Integration Points
- How components communicate
- File formats and schemas
- Timing and scheduling

### 5. Risk Mitigation
- What could go wrong (including RSS feed failures)
- Fallback behaviors
- Monitoring approach

---

## Development Principles

1. **Incremental**: Each phase produces working, testable code
2. **Reference the spec**: Check `Architect.md` for details
3. **Reference the docs**: Use `aster_futures_api.md` for exchange specifics and other API documentation listed below.
4. **Fail-safe**: Always define default behavior when AI/data unavailable
5. **Dual classification**: Direction and volatility are separate dimensions
6. **Economic awareness**: Block trading around high-impact releases
7. **Cost optimization**: Free RSS feeds + Haiku classification over paid APIs

---

## Constraints

- Python 3.11+
- Freqtrade framework for strategy execution
- Anthropic API: claude-haiku-4-5, claude-sonnet-4-5, claude-opus-4-5
- Aster DEX for exchange (not Binance/BTCC)
- FRED API for economic data (free) and ALFRED for historical data sets for backtesting
- **RSS feeds for news** (feedparser library) - NOT CryptoPanic
- Budget: ~$65-95/month total (reduced from $275+ with CryptoPanic)

---

## Key Schemas to Implement

### regime.json structure:
```json
{
  "global_state": {
    "direction_regime": "BULLISH|BEARISH|RANGEBOUND",
    "volatility_regime": "LOW|MED|HIGH|EXTREME",
    "regime_confidence": 0.0-1.0
  },
  "escalation_status": {"active": false},
  "pair_states": {...},
  "volatility_context": {"capivix_btc": 45.2},
  "economic_context": {"trading_blackout": false},
  "news_context": {
    "last_escalation": {
      "timestamp": "2024-01-15T14:35:00Z",
      "headline_summary": "SEC regulatory action",
      "impact_level": "HIGH"
    },
    "sentiment_24h": {
      "avg_sentiment": 0.15,
      "breaking_count": 1
    }
  }
}
```

### News Item Database Schema:
```sql
CREATE TABLE news_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source VARCHAR(50) NOT NULL,
    title TEXT NOT NULL,
    summary TEXT,
    url TEXT UNIQUE,
    url_hash VARCHAR(64) NOT NULL,
    published_at DATETIME NOT NULL,
    fetched_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    -- Haiku classification
    processed BOOLEAN DEFAULT FALSE,
    sentiment_score DECIMAL(4, 3),
    relevance_score DECIMAL(4, 3),
    urgency VARCHAR(20),
    affected_assets TEXT,
    one_line_summary TEXT,
    
    -- Escalation tracking
    escalated BOOLEAN DEFAULT FALSE,
    escalation_reason TEXT,
    escalation_model VARCHAR(50),
    escalation_response TEXT,
    escalated_at DATETIME,
    
    processed_at DATETIME
);
```

### Haiku News Classification Prompt:
```text
Analyze this crypto news headline for trading relevance.

HEADLINE: {headline}
SUMMARY: {summary}
SOURCE: {source}
PUBLISHED: {published_at}

Respond with JSON only:
{
  "sentiment": <float -1.0 to 1.0>,
  "relevance": <float 0.0 to 1.0>,
  "urgency": "LOW" | "MEDIUM" | "HIGH" | "BREAKING",
  "assets": ["BTC", "ETH", ...],
  "escalate": true | false,
  "escalation_reason": "<why>" | null,
  "one_line_summary": "<10 word summary>"
}

ESCALATION TRIGGERS (set escalate=true):
- Regulatory action (SEC, CFTC, DOJ, international)
- Exchange hack, insolvency, withdrawal suspension
- Major institutional entry/exit (ETF, corporate treasury)
- Protocol exploit, vulnerability, major bug
- Unexpected macro event with crypto impact
- Market-moving whale activity confirmed
- Stablecoin depeg or major DeFi protocol failure

Be conservative with BREAKING - most news is LOW or MEDIUM.
```

---

## Environment Variables (Updated)

```bash
# Exchange
ASTER_API_KEY=
ASTER_API_SECRET=

# AI
ANTHROPIC_API_KEY=

# Data Sources  
COINAPI_API_KEY=
FRED_API_KEY=
# Note: No CRYPTOPANIC_API_KEY - using free RSS feeds

# Notifications
TELEGRAM_BOT_TOKEN=
TELEGRAM_CHAT_ID=
```

---

## Timing Configuration

| Component | Schedule |
|-----------|----------|
| RSS Fetch | Every 5 min |
| Haiku (market anomaly) | Every 5 min |
| Haiku (news classification) | On new articles |
| Sonnet | Every 30 min + on escalation |
| Opus | 05:00, 17:00 UTC + on escalation |
| FRED Refresh | 06:00 UTC |

---

## Cost Budget (Updated)

| Component | Monthly Cost |
|-----------|--------------|
| AI API (Haiku news + tiers) | ~$35-50 |
| VPS | ~$20-30 |
| CoinAPI | ~$10-15 |
| FRED API | Free |
| RSS Feeds | Free |
| **Total** | **~$65-95** |

**Savings vs CryptoPanic**: ~$200/month

---

## Start Here

1. Read `/mnt/project/Architect.md` completely (v2.1 with RSS integration)
2. Read `/mnt/project/aster_futures_api.md` for exchange details
3. Create your implementation plan
4. Present the plan for review before coding

**Do not write code yet. Focus on planning a systematic build approach.**

---

*Version 2.1 | December 2024 | News: RSS + Haiku Sentiment*
