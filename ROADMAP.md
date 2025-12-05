# Development Roadmap - Hybrid AI Trading System v2.1

**Last Updated:** December 5, 2024
**Current Phase:** Phase 0 Complete ✓
**Next Phase:** Phase 1 - Data Layer

---

## Phase Overview

| Phase | Duration | Status | Completion |
|-------|----------|--------|------------|
| Phase 0: Foundation | 2 days | ✅ COMPLETE | 100% |
| Phase 1: Data Layer | 5 days | 🔜 NEXT | 0% |
| Phase 2: Intelligence Layer | 6 days | ⏳ Pending | 0% |
| Phase 3: Execution Layer | 4 days | ⏳ Pending | 0% |
| Phase 4: Integration & Testing | 4 days | ⏳ Pending | 0% |
| Phase 5: Deployment | 7+ days | ⏳ Pending | 0% |

**Total Estimated Timeline:** 28-30 days to production

---

## ✅ Phase 0: Foundation & Setup (COMPLETE)

**Dates:** Dec 5, 2024
**Duration:** 1 day (accelerated)

### Completed
- [x] Project structure created (47 files)
- [x] Configuration system (Pydantic settings)
- [x] Pydantic schemas for all models
- [x] AI prompt templates (5 prompts)
- [x] Database schemas (4 databases)
- [x] Utility functions (logger, helpers)
- [x] Docker configuration
- [x] Setup scripts (Windows + Linux)
- [x] API verification script
- [x] Documentation (README, roadmap)

### Deliverables
- ✅ Complete file structure
- ✅ Requirements.txt with all dependencies
- ✅ .env.example template
- ✅ Database initialization script
- ✅ Comprehensive documentation

---

## 🔜 Phase 1: Data Layer (NEXT)

**Estimated Duration:** 5 days
**Goal:** Reliable, tested data ingestion from all sources

### Phase 1A: Aster DEX Connector (Days 1-2)
- [ ] REST client with HMAC SHA256 authentication
- [ ] WebSocket handler (ping/pong, 24h reconnect)
- [ ] OHLCV fetcher (5m, 1h, 4h, 1d)
- [ ] Funding rate fetcher
- [ ] SQLite storage integration
- [ ] Unit tests with mocked responses
- [ ] Integration test against Aster testnet

**Files to Create:**
- `src/data/aster_client.py`
- `src/data/aster_websocket.py`
- `tests/unit/test_aster_client.py`
- `tests/integration/test_aster_live.py`

### Phase 1B: CoinAPI Volatility (Day 2)
- [ ] REST client for CAPIVIX index
- [ ] WebSocket subscription (optional)
- [ ] Caching with staleness detection
- [ ] Rate limiter (10 calls/min)
- [ ] Unit tests

**Files to Create:**
- `src/data/coinapi_client.py`
- `tests/unit/test_coinapi_client.py`

### Phase 1C: FRED Economic Calendar (Day 3)
- [ ] fredapi integration wrapper
- [ ] Release calendar fetcher
- [ ] High-impact release tracking
- [ ] "Time until next release" calculator
- [ ] Blackout period detection
- [ ] Unit tests

**Files to Create:**
- `src/data/fred_client.py`
- `tests/unit/test_fred_client.py`

### Phase 1D: RSS News Integration (Days 3-4)
- [ ] RSS fetcher with feedparser
- [ ] Multi-source aggregation (4 feeds)
- [ ] URL deduplication (hash-based)
- [ ] Title similarity detection
- [ ] Asset keyword filtering
- [ ] SQLite storage with indexing
- [ ] Polling scheduler
- [ ] Error handling (feed failures)
- [ ] Unit tests

**Files to Create:**
- `src/data/rss_fetcher.py`
- `tests/unit/test_rss_fetcher.py`
- `tests/fixtures/sample_rss_feed.xml`

### Phase 1E: News Processor (Haiku Classification) (Days 4-5)
- [ ] Haiku news classification
- [ ] Batch processing support
- [ ] Escalation trigger logic
- [ ] Database integration
- [ ] Token usage tracking
- [ ] Unit tests with mocked AI responses

**Files to Create:**
- `src/data/news_processor.py`
- `tests/unit/test_news_processor.py`
- `tests/fixtures/sample_news_items.json`

### Phase 1F: Database Layer (Day 5)
- [ ] DatabaseManager class
- [ ] CRUD operations for all tables
- [ ] Connection pooling
- [ ] Automatic cleanup (90-day retention)
- [ ] Unit tests

**Files to Create:**
- `src/data/database.py`
- `tests/unit/test_database.py`

### Phase 1 Validation Criteria
- ✅ All data sources fetching successfully
- ✅ RSS feeds deduplicating correctly
- ✅ News classification working with Haiku
- ✅ All data persisting to SQLite
- ✅ Unit test coverage >80%
- ✅ Integration tests passing
- ✅ Error handling verified

---

## ⏳ Phase 2: Intelligence Layer

**Estimated Duration:** 6 days

### Phase 2A: Context Bridge (Day 1)
- [ ] regime.json management
- [ ] daily_activity.json management
- [ ] oracle_memory.json management
- [ ] Atomic file writes
- [ ] Staleness checking
- [ ] Daily rotation logic

### Phase 2B: Haiku Scout (Days 2-3)
- [ ] Market anomaly detection
- [ ] News classification pipeline
- [ ] Economic event awareness
- [ ] Escalation triggers
- [ ] 5-minute scheduler

### Phase 2C: Sonnet Tactician (Days 3-4)
- [ ] Tactical assessment prompt
- [ ] News deep dive prompt
- [ ] 30-minute scheduler
- [ ] ±0.5 bounds enforcement
- [ ] Escalation logic

### Phase 2D: Opus Strategist (Days 4-5)
- [ ] Strategic forecast prompt
- [ ] 12-hour scheduler (05:00, 17:00 UTC)
- [ ] Oracle memory management
- [ ] Self-reflection logic
- [ ] Dual regime setting

### Phase 2E: Escalation Coordinator (Day 6)
- [ ] State machine implementation
- [ ] Trading suspension logic
- [ ] 2-minute timeout enforcement
- [ ] News escalation priority

---

## ⏳ Phase 3: Execution Layer

**Estimated Duration:** 4 days

### Phase 3A: Aster Exchange Adapter (Days 1-2)
- [ ] CCXT compatibility check
- [ ] Custom adapter (if needed)
- [ ] Order placement
- [ ] Position tracking
- [ ] Stop-loss handling

### Phase 3B: Risk Manager (Day 3)
- [ ] Position size calculation
- [ ] Stop-loss placement
- [ ] Drawdown state machine
- [ ] Circuit breakers
- [ ] Economic blackout enforcement

### Phase 3C: Hybrid Strategy (Day 4)
- [ ] Freqtrade IStrategy class
- [ ] Technical indicators
- [ ] Direction-based entries
- [ ] Volatility-based sizing
- [ ] Regime state consumption

---

## ⏳ Phase 4: Integration & Testing

**Estimated Duration:** 4 days

### Phase 4A: Scheduler Orchestration (Day 1)
- [ ] APScheduler setup
- [ ] All component scheduling
- [ ] Job coordination

### Phase 4B: Testing Suites (Days 2-3)
- [ ] News pipeline end-to-end test
- [ ] Escalation flow test
- [ ] Economic blackout test
- [ ] Regime transition tests

### Phase 4C: Paper Trading (Day 4)
- [ ] 3-day paper trading run
- [ ] Performance monitoring
- [ ] Cost tracking verification

---

## ⏳ Phase 5: Deployment

**Estimated Duration:** 7+ days

### Phase 5A: Docker Setup (Day 1)
- [ ] Container build testing
- [ ] Volume mounting verification
- [ ] Network configuration

### Phase 5B: 7-Day Dry Run (Days 2-8)
- [ ] All systems operational
- [ ] Daily performance review
- [ ] Cost tracking
- [ ] Error monitoring

### Phase 5C: Staged Rollout (Days 9+)
- [ ] Stage 1: Single pair, 10% size (3 days)
- [ ] Stage 2: Two pairs, 50% size (3 days)
- [ ] Stage 3: Full deployment
- [ ] 30-day monitoring period

---

## Key Milestones

| Milestone | Target Date | Status |
|-----------|-------------|--------|
| Phase 0 Complete | Dec 5, 2024 | ✅ DONE |
| Phase 1 Complete | Dec 10, 2024 | 🔜 |
| Phase 2 Complete | Dec 16, 2024 | ⏳ |
| Phase 3 Complete | Dec 20, 2024 | ⏳ |
| Phase 4 Complete | Dec 24, 2024 | ⏳ |
| Phase 5A Complete | Dec 25, 2024 | ⏳ |
| Dry Run Complete | Jan 1, 2025 | ⏳ |
| Production Launch | Jan 10, 2025 | ⏳ |

---

## Success Metrics

### MVP (End of Phase 4)
- [ ] Three AI tiers operational
- [ ] RSS news pipeline functioning
- [ ] Dual classification working
- [ ] Economic calendar active
- [ ] Trades executing in paper mode
- [ ] Risk limits enforced

### 90-Day Performance (Post-Launch)
- [ ] Win rate >50%
- [ ] Sharpe ratio >1.2
- [ ] Max drawdown <12%
- [ ] Direction accuracy >60%
- [ ] Volatility accuracy >55%
- [ ] News escalation precision >65%

### Cost Validation
- [ ] AI API: $35-50/month
- [ ] VPS: $20-30/month
- [ ] CoinAPI: $10-15/month
- [ ] **Total: $65-95/month** ✅

---

## Risk Register

| Risk | Mitigation | Status |
|------|-----------|--------|
| RSS feed failures | Multi-source + caching | 🟢 Planned |
| API rate limits | Client-side limiters | 🟢 Planned |
| AI tier timeouts | 2-min hard timeout | 🟢 Planned |
| Database corruption | Daily backups + WAL | 🟢 Planned |
| Cost overruns | Hard monthly cap | 🟢 Planned |

---

**Updated by:** Claude (Phase 0 completion)
**Next Update:** After Phase 1 completion
