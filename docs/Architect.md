# Hybrid AI/Algorithmic Crypto Trading System
## Architecture & Build Guide v2.1

---

# SECTION 1: PROJECT OVERVIEW

## 1.1 What We're Building

A **three-tier neuro-symbolic trading system** that combines:
- **Deterministic execution** via Freqtrade (Python) for reliable, testable trade logic
- **Tiered AI intelligence** (Haiku → Sonnet → Opus) for market direction and volatility classification
- **Futures trading** on Aster DEX for long/short capability on top crypto pairs
- **Macroeconomic awareness** via FRED/ALFRED integration for economic event context
- **AI-powered news sentiment** via RSS feeds + Haiku classification (cost-optimized alternative to paid APIs)

## 1.2 Core Design Principles

| Principle | Implementation |
|-----------|----------------|
| **AI advises, algorithms execute** | AI modulates parameters; Freqtrade enforces hard risk limits |
| **Escalation over authority** | Lower tiers detect and escalate; higher tiers decide |
| **Continuity through logging** | Each tier sees appropriate context from its own history |
| **Fail-safe defaults** | If AI is stale/unavailable, system uses conservative defaults |
| **Incremental buildability** | Each component works standalone before integration |
| **Cost optimization** | Free RSS feeds + minimal AI calls vs expensive paid APIs |

## 1.3 Trading Scope

**Pairs**: BTC/USDT, ASTER/USDT, SOL/USDT, BNB/USDT, ZEC/USDT (perpetual futures)
**Exchange**: Aster DEX (decentralized futures exchange)
**Direction**: Long and short (symmetric treatment)
**Timeframe**: 5-minute candles, intraday focus

## 1.4 Project Folder Reference

The `C:\Users\Treemolo\Desktop\Crypto_Bot\docs` folder contains essential documentation:

| Document | Contents | Use For |
|----------|----------|---------|
| `aster_futures_api.md` | Complete REST + WebSocket API documentation | Exchange integration |
| `COINAPI_for_indexes.md` | PRIMKT, VWAP, CAPIVIX indexes | Volatility data integration |
| `openapi.json` | CoinAPI OpenAPI specification | API client generation |
| `Preventing_Overfitting_and_Lookahead_Bias...` | Backtesting best practices | Validation methodology |
| `neuron_networks_for_trading.pdf` | Neural net integration (optional enhancement) |

**External Resources**:
- FRED API repos in local `FRED_repos` directory C:\Users\Treemolo\Desktop\Crypto_Bot\docs\FRED_repos
	- `fredapi` Python library for FRED/ALFRED access

- `CoinAPI full repo directory | C:\Users\Treemolo\Desktop\Crypto_Bot\docs\CoinAPI_repos\CoinAPI
	-Search for more information on CoinAPI integration.


**Always reference these documents when implementing related components.**

---

# SECTION 2: ARCHITECTURE OVERVIEW

## 2.1 System Layers

```
┌─────────────────────────────────────────────────────────────────────────┐
│                              INTELLIGENCE LAYER                          │
│  ┌─────────────┐     ┌─────────────┐     ┌─────────────┐               │
│  │   HAIKU     │     │   SONNET    │     │    OPUS     │               │
│  │   Scout     │────▶│  Tactician  │────▶│  Strategist │               │
│  │   (5 min)   │     │  (30 min)   │     │   (12 hr)   │               │
│  │             │     │             │     │             │               │
│  │ • Anomaly   │     │ • Adjust    │     │ • Deep      │               │
│  │   detection │     │   confidence│     │   analysis  │               │
│  │ • Tripwire  │     │ • ±0.5 max  │     │ • Direction │               │
│  │ • NEWS      │     │ • Escalate  │     │ + Volatility│               │
│  │   SENTIMENT │     │   if >0.5   │     │   setting   │               │
│  │   (RSS+AI)  │     │   or regime │     │ • Self-     │               │
│  │             │     │   change    │     │   reflection│               │
│  └─────────────┘     └─────────────┘     └─────────────┘               │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                              CONTEXT BRIDGE                              │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────────────┐ │
│  │  regime.json    │  │ daily_activity  │  │   oracle_memory.json    │ │
│  │  (Live State)   │  │ .json (Chain)   │  │   (10-day Rolling)      │ │
│  └─────────────────┘  └─────────────────┘  └─────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                             EXECUTION LAYER                              │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────────────┐ │
│  │   Freqtrade     │  │  Risk Manager   │  │   Aster DEX Connector   │ │
│  │   Strategy      │  │                 │  │                         │ │
│  │                 │  │ • Position size │  │ • REST API              │ │
│  │ • Indicators    │  │ • Stop-loss     │  │ • WebSocket             │ │
│  │ • Entry/Exit    │  │ • Drawdown      │  │ • Order execution       │ │
│  │ • Regime-aware  │  │ • No-trade zone │  │ • Position tracking     │ │
│  └─────────────────┘  └─────────────────┘  └─────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                               DATA LAYER                                 │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌───────────────┐  │
│  │ Aster OHLCV │  │ CoinAPI     │  │ RSS News    │  │ FRED/ALFRED   │  │
│  │ + Funding   │  │ CAPIVIX     │  │ + Haiku AI  │  │ Economic Cal  │  │
│  └─────────────┘  └─────────────┘  └─────────────┘  └───────────────┘  │
│                                                                          │
│  ┌───────────────────────────────────────────────────────────────────┐  │
│  │   SQLite: market_data.db │ performance.db │ sentiment.db │ econ.db │  │
│  └───────────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────────┘
```

## 2.2 AI Tier Responsibilities

### Tier 1: Haiku Scout (Every 5 Minutes)
**Role**: Lightweight tripwire - detect anomalies, classify news sentiment, escalate or stay silent
**Does NOT**: Output to regime.json, make trading decisions, log routine checks
**News Sentiment Duties**:
- Fetch and deduplicate RSS feeds
- Classify each headline: sentiment (-1 to 1), relevance (0 to 1), urgency (LOW/MEDIUM/HIGH/BREAKING)
- Flag articles for escalation based on market-moving potential

**Escalates to Sonnet when**:
- Price moves >2% in 5 minutes or >4% in 15 minutes
- Volume exceeds 3x the 20-period average
- CAPIVIX increases >15%
- Funding rate exceeds ±0.05%
- **News classified as BREAKING or HIGH urgency with high relevance**
- **News sentiment strongly negative (<-0.7) for tracked assets**
- Major economic release within 30 minutes (FRED calendar)
- Exchange API errors exceed threshold

### Tier 2: Sonnet Tactician (Every 30 Minutes + On Escalation)
**Role**: Adjust confidence within bounds, maintain intraday context chain
**Authority**: Confidence adjustments up to ±0.5 from Opus baseline
**Sees**: Current Opus forecast + its own update chain (full day history)
**News Deep Dive**: When Haiku escalates news, Sonnet analyzes full context and impact
**Escalates to Opus when**:
- Proposed adjustment exceeds ±0.5
- Direction regime change warranted (BULLISH→BEARISH, etc.)
- Volatility regime change warranted
- Confidence would drop below 0.3 (danger zone)
- **Major market-moving news requiring strategic reassessment**

### Tier 3: Opus Strategist (05:00 UTC + 17:00 UTC + On Escalation)
**Role**: Deep analysis, dual classification, self-reflection on past predictions
**Authority**: Full - sets direction regime, volatility regime, baseline confidence
**Sees**: Oracle Memory (10-day rolling history of own predictions + outcomes)
**Outputs**: New 12-hour forecast, evaluates Sonnet's proposed changes if escalated

## 2.3 Dual Classification System

### Direction Regime (Market Bias)
| Regime | Definition | Strategy Implication |
|--------|------------|----------------------|
| **BULLISH** | Clear uptrend, positive momentum | Favor longs, buy dips, let winners run |
| **BEARISH** | Clear downtrend, negative momentum | Favor shorts, sell rallies, quick exits |
| **RANGEBOUND** | Consolidation, no clear direction | Fade extremes, mean reversion, tight targets |

### Volatility Regime (Risk Environment)
| Volatility | Definition | Strategy Implication |
|------------|------------|----------------------|
| **LOW** | ATR <1%, CAPIVIX <30, calm | Larger positions, tighter stops, smaller targets |
| **MED** | ATR 1-2%, CAPIVIX 30-50, normal | Standard position sizing and risk parameters |
| **HIGH** | ATR 2-4%, CAPIVIX 50-70, elevated | Reduce size, widen stops, increase confirmation |
| **EXTREME** | ATR >4%, CAPIVIX >70, crisis | Minimal exposure or sit out, widest stops |

### Combined State Matrix example

| Direction + Volatility | Action Profile |
|------------------------|----------------|
| BULLISH + LOW | Aggressive longs, tight stops, pyramid winners |
| BULLISH + HIGH | Cautious longs, wider stops, reduced size |
| BEARISH + EXTREME | Minimal shorts or flat, wait for clarity |
| RANGEBOUND + MED | Mean reversion, fade extremes, quick profits |

## 2.4 Escalation Flow

```
Normal Operation:
─────────────────
[Haiku 5M] ──(silent)──▶ [Continue]
     │
     ├──(market anomaly)──▶ [Sonnet] ──(within bounds)──▶ [Update regime.json]
     │                           │
     └──(news escalation)──▶ [Sonnet Deep Dive] ──(exceeds bounds)──▶ [ESCALATE TO OPUS]
                                                                              │
                                                                              ▼
                                                                     [TRADING SUSPENDED]
                                                                              │
                                                                     [Opus evaluates]
                                                                              │
                                                                     [Update regime.json]
                                                                              │
                                                                     [TRADING RESUMED]

Scheduled Operation:
────────────────────
[Sonnet 30M] ──(routine check)──▶ [Update if needed]

[Opus 12H] ──(05:00 UTC)──▶ [Full analysis, new forecast]
[Opus 12H] ──(17:00 UTC)──▶ [Full analysis, new forecast]
```

---

# SECTION 3: DATA SOURCES

## 3.1 Aster DEX Integration

**Reference**: `aster_futures_api.md`

### API Endpoints
| Type | URL | Purpose |
|------|-----|---------|
| REST Base | `https://fapi.asterdex.com` | Account, orders, positions |
| WebSocket | `wss://fstream.asterdex.com` | Real-time market data |

### Authentication
- API Key in header: `X-MBX-APIKEY`
- Signature: HMAC SHA256 of query string + request body
- Timestamp required for signed endpoints
- recvWindow for timing security (default 5000ms)

### Key Endpoints
| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/fapi/v1/ping` | GET | Test connectivity |
| `/fapi/v1/klines` | GET | OHLCV candlestick data |
| `/fapi/v1/ticker/price` | GET | Current prices |
| `/fapi/v1/fundingRate` | GET | Funding rate history |
| `/fapi/v1/order` | POST | Place order |
| `/fapi/v1/positionRisk` | GET | Position information |
| `/fapi/v1/listenKey` | POST | Start user data stream |

### WebSocket Streams
- Market data: `/ws/<streamName>` (e.g., `btcusdt@kline_5m`)
- Combined: `/stream?streams=<stream1>/<stream2>`
- User data: `/ws/<listenKey>`
- Ping/pong every 5 minutes required
- 24-hour connection limit, auto-reconnect needed

### Rate Limits
- Request weight: 2400/minute
- Orders: 1200/minute
- 10 messages/second per WebSocket connection
- Max 200 streams per connection

## 3.2 CoinAPI Volatility Data

**Reference**: `COINAPI_for_indexes.odt`

### Indexes Used
| Index | ID Pattern | Purpose |
|-------|------------|---------|
| CAPIVIX | `IDX_VOL_CAPIVIX_BTC_USD` | 30-day implied volatility |
| PRIMKT | `IDX_REFRATE_PRIMKT_BTC_USD` | Principal market price |
| VWAP | `IDX_REFRATE_VWAP_BTC` | Volume-weighted average |

### Integration
- REST: `https://rest.coinapi.io/v1/indexes/{index_id}/current`
- WebSocket: `wss://ws-api.indexes.coinapi.io`
- Free tier: $0.60/1000 calls

## 3.3 FRED Economic Calendar

**Purpose**: Macroeconomic context and event awareness for AI tiers

### API Details
- Base URL: `https://api.stlouisfed.org/fred/`
- Authentication: API key in query parameter
- Python library: `fredapi` (pip install fredapi)

### Key Endpoints
| Endpoint | Purpose |
|----------|---------|
| `fred/releases` | List all economic releases |
| `fred/release/dates` | Release dates for specific release |
| `fred/releases/dates` | All upcoming release dates |
| `fred/series/observations` | Actual data values |

### High-Impact Releases to Track
| Release ID | Name | Frequency | Impact |
|------------|------|-----------|--------|
| 10 | Employment Situation (NFP) | Monthly | HIGH |
| 21 | Consumer Price Index (CPI) | Monthly | HIGH |
| 53 | Gross Domestic Product | Quarterly | HIGH |
| 18 | FOMC Statement | 8x/year | EXTREME |
| 46 | Producer Price Index | Monthly | MEDIUM |

### Integration with AI Context
```json
"economic_calendar": {
  "next_24h_releases": [
    {
      "release_id": 10,
      "name": "Employment Situation",
      "scheduled_time": "2024-01-15T13:30:00Z",
      "impact": "HIGH",
      "hours_until": 8.5
    }
  ],
  "recent_releases": [
    {
      "name": "CPI",
      "released_at": "2024-01-11T13:30:00Z",
      "headline": "CPI +0.3% MoM",
      "vs_expectation": "INLINE"
    }
  ]
}
```

## 3.4 News Data: RSS Feeds + Haiku Sentiment Analysis

**Purpose**: Cost-effective alternative to CryptoPanic ($200/month saved)

### RSS Sources (Free)

| Source | URL | Priority | Typical Delay |
|--------|-----|----------|---------------|
| Cointelegraph | `https://cointelegraph.com/rss` | 1 | ~10 min |
| CoinDesk | `https://www.coindesk.com/arc/outboundfeeds/rss/` | 1 | ~10 min |
| Decrypt | `https://decrypt.co/feed` | 2 | ~15 min |
| The Block | `https://www.theblock.co/rss.xml` | 1 | ~10 min |

### RSS Configuration
```python
RSS_SOURCES = [
    {
        "name": "cointelegraph",
        "url": "https://cointelegraph.com/rss",
        "priority": 1,
        "poll_interval_seconds": 300,
        "enabled": True
    },
    {
        "name": "coindesk", 
        "url": "https://www.coindesk.com/arc/outboundfeeds/rss/",
        "priority": 1,
        "poll_interval_seconds": 300,
        "enabled": True
    },
    {
        "name": "decrypt",
        "url": "https://decrypt.co/feed",
        "priority": 2,
        "poll_interval_seconds": 300,
        "enabled": True
    },
    {
        "name": "theblock",
        "url": "https://www.theblock.co/rss.xml",
        "priority": 1,
        "poll_interval_seconds": 300,
        "enabled": True
    }
]
```

### Haiku Sentiment Classification Pipeline

```
┌─────────────────────────────────────────────────────────────────┐
│                    RSS INGESTION (Every 5 min)                   │
├─────────────────────────────────────────────────────────────────┤
│  1. Fetch all RSS feeds (feedparser library)                    │
│  2. Deduplicate by URL hash + title similarity                  │
│  3. Filter for tracked assets (BTC, SOL, BNB, ZEC, ASTER)      │
│  4. Store raw items to news_items table                         │
└──────────────────────────┬──────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│              HAIKU CLASSIFICATION (Per Unprocessed Item)         │
├─────────────────────────────────────────────────────────────────┤
│  Input: headline + summary snippet (first 500 chars)            │
│  Output JSON:                                                    │
│    - sentiment: float -1.0 to 1.0                               │
│    - relevance: float 0.0 to 1.0                                │
│    - urgency: LOW | MEDIUM | HIGH | BREAKING                    │
│    - affected_assets: [BTC, ETH, ...]                           │
│    - escalate: boolean                                          │
│    - escalation_reason: string | null                           │
│    - one_line_summary: string (10 words max)                    │
└──────────────────────────┬──────────────────────────────────────┘
                           │
              ┌────────────┴────────────┐
              │     escalate = true?    │
              └────────────┬────────────┘
                    │ YES         │ NO
                    ▼             ▼
         ┌──────────────┐   ┌──────────────┐
         │   SONNET     │   │  Store &     │
         │  Deep Dive   │   │  Continue    │
         └──────────────┘   └──────────────┘
```

### Haiku News Classification Prompt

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
  "escalation_reason": "<why this needs deeper analysis>" | null,
  "one_line_summary": "<10 word summary>"
}

ESCALATION TRIGGERS (set escalate=true):
- Regulatory action (SEC, CFTC, DOJ, international regulators)
- Exchange hack, insolvency, withdrawal suspension
- Major institutional entry/exit (ETF, corporate treasury)
- Protocol exploit, vulnerability, or major bug
- Unexpected macro event with crypto impact
- Market-moving whale activity confirmed
- Any headline suggesting >5% price impact potential
- Stablecoin depeg or major DeFi protocol failure

Be conservative with BREAKING - reserve for genuinely urgent news.
Most news should be LOW or MEDIUM urgency.
```

### News Escalation Triggers

| Condition | Action |
|-----------|--------|
| urgency = BREAKING | Immediate Sonnet escalation |
| urgency = HIGH AND relevance > 0.8 | Sonnet escalation |
| sentiment < -0.7 AND relevance > 0.6 | Sonnet escalation |
| sentiment > 0.8 AND relevance > 0.7 | Sonnet escalation (positive catalyst) |
| Multiple HIGH urgency in 15 min | Sonnet escalation (news cluster) |

### News Database Schema (SQLite: `sentiment.db`)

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
    
    -- Haiku classification results
    processed BOOLEAN DEFAULT FALSE,
    sentiment_score DECIMAL(4, 3),
    relevance_score DECIMAL(4, 3),
    urgency VARCHAR(20),
    affected_assets TEXT,  -- JSON array
    one_line_summary TEXT,
    
    -- Escalation tracking
    escalated BOOLEAN DEFAULT FALSE,
    escalation_reason TEXT,
    escalation_model VARCHAR(50),
    escalation_response TEXT,
    escalated_at DATETIME,
    
    processed_at DATETIME,
    haiku_cost_tokens INTEGER
);

CREATE INDEX idx_news_published ON news_items(published_at DESC);
CREATE INDEX idx_news_urgency ON news_items(urgency, published_at DESC);
CREATE INDEX idx_news_unprocessed ON news_items(processed, fetched_at);
CREATE INDEX idx_news_escalated ON news_items(escalated, escalated_at DESC);
CREATE INDEX idx_news_url_hash ON news_items(url_hash);
```

### Sonnet News Deep Dive (On Escalation)

When Haiku flags news for escalation, Sonnet receives enriched context:

```json
{
  "escalation_type": "NEWS",
  "news_item": {
    "headline": "SEC Files Emergency Motion Against Major Exchange",
    "source": "coindesk",
    "published_at": "2024-01-15T14:28:00Z",
    "haiku_analysis": {
      "sentiment": -0.85,
      "relevance": 0.95,
      "urgency": "BREAKING",
      "escalation_reason": "Major regulatory action against exchange"
    }
  },
  "market_context": {
    "btc_price": 42850.00,
    "btc_change_1h": -1.2,
    "current_regime": "BULLISH",
    "current_confidence": 0.72
  },
  "recent_news_context": [
    // Last 2 hours of classified news for pattern detection
  ]
}
```

### Trade-offs vs CryptoPanic

| Factor | RSS + Haiku | CryptoPanic |
|--------|-------------|-------------|
| **Cost** | ~$3-5/month | $200/month |
| **Latency** | 10-15 min typical | Real-time |
| **Source diversity** | 4 major sources | 40+ aggregated |
| **Pre-scored sentiment** | Haiku inference | Built-in votes |
| **"Breaking" flags** | AI inference | Native feature |
| **Maintenance** | RSS format changes | API versioning |

**Recommendation**: The $195+/month savings significantly outweigh the latency trade-off for a system operating on 5-minute decision cycles.

---

# SECTION 4: LOGGING ARCHITECTURE

## 4.1 Three-Layer Log System

### Layer 1: Oracle Memory (`oracle_memory.json`)
**Purpose**: Opus self-reflection
**Retention**: Rolling 10 days (~20 entries)
**Updated by**: Opus

```json
{
  "analysis_id": "opus_2024-01-15_AM",
  "timestamp": "2024-01-15T05:05:00Z",
  "prediction": {
    "direction_regime": "BULLISH",
    "volatility_regime": "MED",
    "confidence": 0.75
  },
  "outcome": {
    "direction_correct": true,
    "volatility_correct": true
  },
  "accuracy_score": 0.85,
  "sonnet_accuracy_summary": "68% directionally correct",
  "news_impact_summary": "2 escalations, 1 regime-relevant"
}
```

### Layer 2: Daily Activity Log (`daily_activity.json`)
**Purpose**: Sonnet context chain
**Retention**: Reset daily at 00:00 UTC
**Updated by**: Sonnet, Haiku (alerts only)

**Includes news escalation log**:
```json
{
  "news_escalations": [
    {
      "timestamp": "2024-01-15T14:35:00Z",
      "headline": "SEC Files Emergency Motion...",
      "haiku_urgency": "BREAKING",
      "sonnet_impact_assessment": 8,
      "regime_adjustment": -0.15,
      "action_taken": "REDUCE_EXPOSURE"
    }
  ]
}
```

### Layer 3: Archive (`logs/archive/YYYY-MM-DD.jsonl`)
**Purpose**: Complete historical record
**Retention**: Indefinite

## 4.2 Sonnet Accuracy Tracking

```json
"sonnet_performance_7d": {
  "total_adjustments": 45,
  "directionally_correct": 31,
  "accuracy_rate": 0.69,
  "false_alarm_rate": 0.15,
  "news_escalation_accuracy": 0.72
}
```

---

# SECTION 5: PHASED BUILD PLAN

## Phase 0: Project Foundation
- [x] Create project structure
- [x] Set up Python 3.11+ environment
- [x] Install dependencies (freqtrade, anthropic, aiohttp, pydantic, fredapi, feedparser)
- [x] Create `.env.template`
- [x] Set up SQLite databases
- [x] Verify API documentation access
- [x] Initialize Git repository
- [x] All APIs verified working

**Git Commit**: After Phase 0 completion and API verification success

## Phase 1: Data Layer

### 1A: Aster DEX Connector
- [x] REST client with HMAC SHA256 auth
- [x] WebSocket with ping/pong and 24h reconnect
- [x] OHLCV fetcher (5m, 1h, 4h, 1d)
- [x] Funding rate fetcher
- [x] SQLite storage (completed in Phase 1E)

**Git Commit**: After completing Aster DEX connector and validating REST/WebSocket connectivity
**Status**: ✅ Complete - All tests passed

### 1B: CoinAPI Volatility
- [x] REST client for CAPIVIX, VWAP, PRIMKT
- [x] WebSocket subscription
- [x] Caching with staleness detection
- [x] Historical data fallback

**Git Commit**: After CAPIVIX integration validated
**Status**: ✅ Complete - All three BTC indexes (CAPIVIX, VWAP, PRIMKT) validated

### 1C: FRED Economic Calendar
- [x] FRED REST API client
- [x] Release calendar fetcher
- [x] High-impact release tracking (NFP, CPI, GDP, FOMC, PPI, Retail Sales)
- [x] "Time until next release" calculator
- [x] Upcoming releases (next 24-48h)
- [x] Recent releases (last 7-14 days)
- [x] Calendar summary with impact levels
- [x] Data caching (1-hour TTL)

**Git Commit**: After FRED calendar successfully fetching releases
**Status**: ✅ Complete - All tests passed, economic calendar operational

### 1D: RSS News Integration
- [x] RSS fetcher with feedparser
- [x] Multi-source aggregation (4 feeds: Cointelegraph, CoinDesk, Decrypt, The Block)
- [x] URL deduplication (SHA256 hash-based)
- [x] Title similarity detection (85% threshold)
- [x] Asset keyword filtering (BTC, SOL, BNB, ZEC, ASTER - ETH removed per user request)
- [x] Crypto relevance filtering
- [x] SQLite storage with proper indexing
- [x] Database migration support
- [ ] Polling scheduler (every 5 min) - deferred to Phase 2B

**Git Commit**: After RSS pipeline functional and storing data
**Status**: ✅ Complete - RSS feeds fetching, deduplication working, database operational

### 1E: SQLite Storage for Market Data
- [x] Database schema with proper indexing
- [x] OHLCV storage and retrieval (with timeframe support)
- [x] Funding rate storage (with mark_price field)
- [x] Ticker and mark price storage
- [x] CoinAPI indexes storage (CAPIVIX, VWAP, PRIMKT)
- [x] Economic releases storage (HIGH/EXTREME impact with actual/forecast/previous values)
- [x] News events storage (Haiku-flagged with sentiment, relevance, urgency)
- [x] Time-range queries
- [x] Database statistics and cleanup utilities
- [x] Integration tests with Aster DEX and CoinAPI clients

**Git Commit**: After market data storage validated with all components
**Status**: ✅ Complete - All 11 tests passed, database operational with enhanced features

## Phase 2: AI Intelligence Layer

### 2A: Context Bridge
- [x] Pydantic schemas (direction + volatility regimes)
- [x] Atomic file writes
- [x] Staleness checking
- [x] Daily rotation
- [x] Oracle memory management
- [x] Regime state management
- [x] Daily activity log with auto-rotation

**Git Commit**: After context bridge implemented and state files validated
**Status**: ✅ Complete - All 14 tests passed, context files operational

### 2B: Haiku Scout
- [x] Deterministic anomaly thresholds
- [x] Economic event awareness
- [x] **RSS news classification pipeline**
- [x] **Haiku sentiment prompt engineering**
- [x] **Escalation trigger logic for news**
- [x] Context bridge integration (logs to daily_activity.json)
- [ ] 5-minute scheduler (deferred to deployment)
- [x] Escalation triggers (market + news)

**Git Commit**: After Haiku Scout operational and anomaly detection validated
**Status**: ✅ Complete - Anomaly detection and news classification operational

### 2C: Sonnet Tactician
- [x] System prompt with confidence adjustment logic
- [x] **News deep dive prompt for escalations**
- [x] Context gathering (market + activity + news)
- [x] Full context loading (including news summary)
- [x] ±0.5 bounds enforcement
- [x] Escalation logic (to Opus)
- [x] Daily activity logging
- [ ] 30-minute scheduler + on-demand (deferred to deployment)

**Git Commit**: After Sonnet tactical adjustments validated
**Status**: ✅ Complete - Confidence adjustments and news deep dive operational

### 2D: Opus Strategist
- [x] System prompt with self-reflection
- [x] Multi-timeframe market analysis (1h/4h/1d)
- [x] Oracle Memory management (20-day rolling window)
- [x] Dual regime setting (direction + volatility)
- [x] Prediction storage for future reflection
- [x] Self-reflection on past forecasts
- [x] News impact retrospective in reflection
- [ ] 12-hour scheduler (05:00, 17:00 UTC) - deferred to deployment

**Git Commit**: After Opus strategic forecasting operational
**Status**: ✅ Complete - Strategic forecasting and self-reflection operational

### 2E: Escalation Coordinator
- [x] State machine
- [x] Trading suspension
- [x] 2-minute timeout
- [x] News escalation priority handling
- [x] Full escalation flow (Haiku→Sonnet→Opus)
- [x] Scheduled check support (Sonnet/Opus)
- [x] Anomaly categorization and prioritization

**Git Commit**: After escalation flow tested (Haiku→Sonnet→Opus)
**Status**: ✅ Complete - Escalation coordinator operational

## Phase 3: Execution Layer

### 3A: Risk Management & Exchange Adapter
- [x] Order placement methods (Aster client)
- [x] Position tracking methods
- [x] Risk Manager class
- [x] Regime-aware position sizing
- [x] Volatility-based stop-loss calculation
- [x] Confidence-based scaling
- [x] Drawdown state machine (5 states)
- [x] Trading permission checks
- [x] Economic blackout handling
- [x] Exposure calculations

**Git Commit**: After risk management validated with test scenarios
**Status**: ✅ Complete - Risk management and trading methods operational

### 3B: Regime-Aware Strategy (Deferred)
- [ ] Freqtrade strategy integration
- [ ] Technical indicators
- [ ] Direction-based entry logic
- [ ] Strategy backtesting

**Git Commit**: After strategy logic complete and indicators validated
**Note**: Can be implemented when needed - Risk Manager provides all necessary regime-aware calculations

## Phase 4: Integration & Testing
- [ ] Scheduler wiring
- [ ] Escalation path testing (including news paths)
- [ ] Paper trading
- [ ] Backtesting framework
- [ ] RSS reliability testing
- [ ] Monitoring & alerts

**Git Commit**: After full integration and initial paper trading results validated

## Phase 5: Deployment
- [ ] Docker setup
- [ ] 7-day dry-run
- [ ] Staged live rollout

**Git Commit**: After 7-day dry-run successful
**Git Commit**: After live deployment and monitoring operational

---

# SECTION 6: GIT WORKFLOW & VERSION CONTROL

## 6.1 Commit Strategy

**Commit after major milestones** where all validations have been confirmed successful.

### Commit Guidelines

1. **Milestone-Based Commits**: Create a commit after completing each phase subsection (e.g., Phase 1A, Phase 1B, etc.)
2. **Validation Required**: Only commit when:
   - All tests pass
   - API integrations validated
   - No broken dependencies
   - Code runs without errors
3. **Meaningful Messages**: Use descriptive commit messages following this format:
   ```
   [Phase X.Y] Brief description

   - Bullet point of what was added/changed
   - Bullet point of what was validated
   - Any important notes
   ```

### Example Commit Messages

```bash
# Phase 0 completion
git commit -m "[Phase 0] Foundation complete - All APIs verified

- Set up project structure and dependencies
- Created configuration and schema files
- Verified Aster DEX, Anthropic, CoinAPI, FRED APIs
- Fixed CoinAPI indexes base URL issue
- All verification scripts passing"

# Phase 1A completion
git commit -m "[Phase 1A] Aster DEX connector operational

- REST client with HMAC SHA256 authentication
- WebSocket client with auto-reconnect
- OHLCV data fetching validated (5m, 1h, 4h, 1d)
- Funding rate fetcher working
- Data stored to SQLite market_data.db"
```

## 6.2 What to Track vs Ignore

### Track (commit to git):
- All source code (`src/`, `config/`)
- Documentation (`docs/`)
- Requirements and dependencies (`requirements.txt`)
- Configuration templates (`.env.template`)
- Database schemas (`.sql` files)
- Test files (`tests/`)
- Docker configuration
- Helper scripts (`.bat`, `.sh`)

### Do NOT track (add to .gitignore):
- API keys and secrets (`.env`)
- Virtual environment (`venv/`)
- SQLite database files (`*.db`)
- State files (`state/*.json`)
- Log files (`logs/`)
- Python cache (`__pycache__/`, `*.pyc`)
- IDE config (`.vscode/`, `.idea/`)
- Temporary files
- Generated data (`data/`)

## 6.3 Branch Strategy (Optional for Solo Development)

For this project, a simple strategy:
- **main**: Stable, tested code after each phase
- **dev** (optional): Work-in-progress between milestones

As a solo developer, you can commit directly to main after each validated milestone.

## 6.4 Remote Repository Setup

If pushing to GitHub/GitLab:
```bash
git remote add origin https://github.com/yourusername/crypto-trading-bot.git
git push -u origin main
```

**IMPORTANT**: Never commit `.env` file to remote repository. Double-check it's in `.gitignore`.

---

# SECTION 7: PROJECT STRUCTURE

```
hybrid-trading-system/
├── config/
│   ├── settings.py
│   ├── rss_sources.py          # RSS feed configuration
│   └── freqtrade_config.json
├── src/
│   ├── data/
│   │   ├── aster_client.py
│   │   ├── aster_websocket.py
│   │   ├── coinapi_client.py
│   │   ├── fred_client.py
│   │   ├── rss_fetcher.py      # RSS aggregation
│   │   ├── news_processor.py   # Haiku classification
│   │   └── database.py
│   ├── intelligence/
│   │   ├── haiku_scout.py
│   │   ├── sonnet_tactician.py
│   │   ├── opus_strategist.py
│   │   ├── escalation.py
│   │   ├── context_bridge.py
│   │   └── prompts/
│   │       ├── haiku_news.txt      # News classification prompt
│   │       ├── sonnet_news_dive.txt # News deep dive prompt
│   │       ├── sonnet_system.txt
│   │       └── opus_system.txt
│   ├── execution/
│   │   ├── aster_adapter.py
│   │   └── risk_manager.py
│   ├── strategy/
│   │   ├── HybridStrategy.py
│   │   └── indicators.py
│   └── utils/
│       ├── schemas.py
│       └── helpers.py
├── state/
├── logs/
├── data/
├── tests/
│   ├── test_rss_fetcher.py
│   ├── test_news_processor.py
│   └── ...
└── docs/
```

---

# SECTION 8: KEY SCHEMAS

## 8.1 regime.json

```json
{
  "updated_at": "ISO timestamp",
  "updated_by": "haiku|sonnet|opus",
  "staleness_threshold_minutes": 15,
  
  "escalation_status": {
    "active": false,
    "type": null,
    "triggered_at": null,
    "timeout_at": null,
    "reason": null
  },
  
  "global_state": {
    "direction_regime": "BULLISH|BEARISH|RANGEBOUND",
    "volatility_regime": "LOW|MED|HIGH|EXTREME",
    "regime_confidence": 0.0-1.0,
    "opus_baseline_confidence": 0.0-1.0,
    "no_go_active": false,
    "emergency_exit": false
  },
  
  "pair_states": {
    "BTC/USDT": {
      "bias": "LONG|SHORT|NEUTRAL",
      "bias_strength": 0.0-1.0,
      "position_size_modifier": 0.25-1.0,
      "veto_longs": false,
      "veto_shorts": false
    }
  },
  
  "volatility_context": {
    "capivix_btc": 45.2,
    "atr_percent_5m": 0.8,
    "funding_rate_btc": 0.012
  },
  
  "economic_context": {
    "next_high_impact_release": {
      "name": "NFP",
      "time": "2024-01-15T13:30:00Z",
      "hours_until": 4.5
    },
    "trading_blackout": false
  },
  
  "news_context": {
    "last_escalation": {
      "timestamp": "2024-01-15T14:35:00Z",
      "headline_summary": "SEC regulatory action",
      "impact_level": "HIGH",
      "regime_adjustment": -0.15
    },
    "sentiment_24h": {
      "avg_sentiment": 0.15,
      "breaking_count": 1,
      "high_urgency_count": 3
    }
  }
}
```

## 8.2 News Item Schema (Pydantic)

```python
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from enum import Enum

class Urgency(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    BREAKING = "BREAKING"

class HaikuNewsClassification(BaseModel):
    sentiment: float  # -1.0 to 1.0
    relevance: float  # 0.0 to 1.0
    urgency: Urgency
    assets: List[str]
    escalate: bool
    escalation_reason: Optional[str]
    one_line_summary: str

class NewsItem(BaseModel):
    id: Optional[int]
    source: str
    title: str
    summary: Optional[str]
    url: str
    url_hash: str
    published_at: datetime
    fetched_at: datetime
    
    # Classification
    processed: bool = False
    classification: Optional[HaikuNewsClassification]
    
    # Escalation
    escalated: bool = False
    escalation_response: Optional[dict]
    escalated_at: Optional[datetime]
```

---

# SECTION 9: CONFIGURATION

## Environment Variables
```bash
# Exchange
ASTER_API_KEY=
ASTER_API_SECRET=

# AI
ANTHROPIC_API_KEY=

# Data Sources
COINAPI_API_KEY=
FRED_API_KEY=

# Notifications
TELEGRAM_BOT_TOKEN=
TELEGRAM_CHAT_ID=
```

**Note**: No CryptoPanic API key required - using free RSS feeds.

## Timing
| Component | Schedule |
|-----------|----------|
| RSS Fetch | Every 5 min |
| Haiku (market) | Every 5 min |
| Haiku (news classification) | On new articles |
| Sonnet | Every 30 min |
| Opus | 05:00, 17:00 UTC |
| FRED Refresh | 06:00 UTC |

## Thresholds
| Parameter | Default |
|-----------|---------|
| HAIKU_PRICE_5M | 2.0% |
| HAIKU_VOLUME | 3.0x |
| HAIKU_NEWS_SENTIMENT_ESCALATE | -0.7 |
| HAIKU_NEWS_RELEVANCE_MIN | 0.6 |
| SONNET_MAX_ADJ | 0.5 |
| ECON_BLACKOUT | 30 min |
| RSS_POLL_INTERVAL | 300 sec |

---

# SECTION 10: SUCCESS CRITERIA

## MVP
- [ ] Three AI tiers operational
- [ ] Dual classification working
- [ ] RSS news pipeline functioning
- [ ] Economic calendar active
- [ ] Trades executing
- [ ] Risk limits enforced

## Performance (90-day)
- Win rate: >50%
- Sharpe: >1.2
- Max DD: <12%
- Direction accuracy: >60%
- Volatility accuracy: >55%
- News escalation accuracy: >65%

## Budget
- AI: ~$35-50/month (includes news classification)
- VPS: ~$20-30/month
- APIs: ~$10-15/month (CoinAPI, FRED only - no CryptoPanic)
- **Total**: ~$65-95/month

**Savings**: ~$200/month vs CryptoPanic approach

---

*Version 2.1 | December 2024 | Exchange: Aster DEX | News: RSS + Haiku*
