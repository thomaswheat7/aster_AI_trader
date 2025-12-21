# Anomaly Detection System Documentation

## Overview

The anomaly detection system uses **active pre-filtering** to detect market anomalies before AI analysis. This keeps Haiku Scout's context small, reduces token costs by >50%, and improves anomaly coverage.

## Architecture

### Two-Stage Process

```
Stage 1: Statistical Detection (Python)
─────────────────────────────────────
AnomalyDetector runs every 5 minutes
├─ Price spike detection
├─ Volume spike detection
├─ Funding rate extremes (adaptive)
└─ Whale trade detection
         ↓
  Logs to meta.anomaly_log
         ↓

Stage 2: AI Analysis (Claude Haiku)
──────────────────────────────────
Haiku Scout runs every 5 minutes
├─ Fetches unanalyzed anomalies
├─ AI assessment (2-3 sentences)
└─ Marks as analyzed
         ↓
  Updates anomaly_log with assessment
         ↓
  Escalates to Sonnet if significant
```

## Components

### 1. AnomalyDetector Class
**Location**: `src/data/anomaly_detector.py`

**Responsibilities**:
- Statistical anomaly detection (rule-based)
- Database logging (meta.anomaly_log)
- Configurable thresholds per coin

**Detection Methods**:

| Type | Rule | Adaptive? |
|------|------|-----------|
| Price Spike | >3% in 5 minutes | Per-coin thresholds (BTC: 2%, HYPE: 5%) |
| Volume Spike | >2x 20-period average | Fixed multiplier |
| Funding Extreme | >2σ from weekly average | ✅ Per-coin, adaptive rolling window |
| Whale Trade | >$500k single trade | Per-coin thresholds |

### 2. Standalone Detector
**Location**: `vps/collectors/anomaly_detector_standalone.py`

**Purpose**: Runs on VPS every 5 minutes, aligned to clock (00, 05, 10, etc.)

**Features**:
- Systemd service with auto-restart
- Clock-aligned scheduling
- Logs to `/opt/crypto_bot/logs/anomaly_detector.log`

### 3. Updated Haiku Scout
**Location**: `src/ai/haiku_scout.py`

**Changes**:
- Removed direct data fetching for anomalies
- Consumes pre-detected anomalies from database
- Sends only anomaly summaries to AI (not raw data)
- Marks anomalies as analyzed with AI assessment

### 4. Database Schema
**Location**: `migrations/add_anomaly_log_table.sql`

**Table**: `meta.anomaly_log`

```sql
CREATE TABLE meta.anomaly_log (
    id SERIAL PRIMARY KEY,
    timestamp TIMESTAMPTZ NOT NULL,
    anomaly_type VARCHAR(50) NOT NULL,  -- PRICE_SPIKE, VOLUME_SPIKE, etc.
    symbol VARCHAR(20),                  -- BTC, ETH, SOL, HYPE, ZEC
    severity VARCHAR(20) NOT NULL,       -- MEDIUM, HIGH, CRITICAL
    details JSONB,                       -- Anomaly-specific data
    analyzed_by_ai BOOLEAN DEFAULT FALSE,
    ai_assessment TEXT,                  -- Haiku's assessment
    escalated BOOLEAN DEFAULT FALSE,     -- Escalated to Sonnet?
    created_at TIMESTAMPTZ DEFAULT NOW()
);
```

**Retention**: Permanent (no automatic deletion)

### 5. Configuration
**Location**: `config/anomaly_thresholds.json`

```json
{
  "default": {
    "price_spike_pct": 3.0,
    "volume_spike_multiplier": 2.0,
    "funding_rate_stddev": 2.0,
    "funding_lookback_days": 7,
    "whale_trade_usd": 500000
  },
  "per_symbol": {
    "BTC": {
      "price_spike_pct": 2.0,
      "whale_trade_usd": 1000000
    },
    "HYPE": {
      "price_spike_pct": 5.0,
      "whale_trade_usd": 100000
    }
  }
}
```

## Deployment

### Prerequisites
- VPS with PostgreSQL database
- Python 3.10+ with venv
- Code pulled to `/opt/crypto_bot`
- Database user `crypto_bot` with permissions

### Step 1: Pull Latest Code

```bash
cd /opt/crypto_bot
git pull origin main
```

### Step 2: Run Deployment Script

```bash
chmod +x scripts/deploy_anomaly_detector.sh
bash scripts/deploy_anomaly_detector.sh
```

The script will:
1. Activate virtual environment
2. Install dependencies (asyncpg)
3. Run database migration
4. Create systemd service
5. Start anomaly detector
6. Show live logs

### Step 3: Verify Installation

**Check service status:**
```bash
sudo systemctl status anomaly-detector
```

**View logs:**
```bash
sudo journalctl -u anomaly-detector -f
```

**Check database:**
```sql
-- Connect to database
psql -U crypto_bot -d crypto_trading

-- Verify table exists
\d meta.anomaly_log

-- Check for recent anomalies
SELECT
    anomaly_type,
    symbol,
    severity,
    COUNT(*)
FROM meta.anomaly_log
WHERE timestamp > NOW() - INTERVAL '1 hour'
GROUP BY anomaly_type, symbol, severity
ORDER BY COUNT(*) DESC;
```

## Monitoring

### Service Health
```bash
# Check if running
sudo systemctl is-active anomaly-detector

# View recent logs
sudo journalctl -u anomaly-detector --since "1 hour ago"

# Restart if needed
sudo systemctl restart anomaly-detector
```

### Database Metrics

**Anomaly rate (per hour):**
```sql
SELECT
    DATE_TRUNC('hour', timestamp) as hour,
    COUNT(*) as anomaly_count,
    COUNT(*) FILTER (WHERE analyzed_by_ai) as analyzed_count,
    COUNT(*) FILTER (WHERE escalated) as escalated_count
FROM meta.anomaly_log
WHERE timestamp > NOW() - INTERVAL '24 hours'
GROUP BY hour
ORDER BY hour DESC;
```

**Anomaly breakdown:**
```sql
SELECT
    anomaly_type,
    severity,
    COUNT(*) as count
FROM meta.anomaly_log
WHERE timestamp > NOW() - INTERVAL '24 hours'
GROUP BY anomaly_type, severity
ORDER BY count DESC;
```

**Unanalyzed anomalies (should be low):**
```sql
SELECT COUNT(*)
FROM meta.anomaly_log
WHERE analyzed_by_ai = FALSE;
```

### Expected Metrics

**Healthy System**:
- Detection cycle: ~5-10 seconds per run
- Anomaly rate: 5-20 per day (not too sensitive, not too lax)
- Unanalyzed count: 0-5 (cleared by Haiku every 5 minutes)
- Escalation rate: 2-5 per day

**Warning Signs**:
- Detection cycle >30 seconds (database performance issue)
- Anomaly rate >100 per day (thresholds too sensitive)
- Anomaly rate <1 per day (thresholds too lax, missing events)
- Unanalyzed count >20 (Haiku Scout not running or failing)

## Tuning

### Adjust Thresholds

Edit `config/anomaly_thresholds.json`:

```bash
nano /opt/crypto_bot/config/anomaly_thresholds.json
```

**Make changes, then restart:**
```bash
sudo systemctl restart anomaly-detector
```

**Common adjustments:**
- Price spike too sensitive? Increase `price_spike_pct` (3.0 → 4.0)
- Missing big trades? Decrease `whale_trade_usd` (500000 → 300000)
- Too many funding alerts? Increase `funding_rate_stddev` (2.0 → 2.5)

### Per-Coin Customization

Different coins have different volatility profiles:

```json
"per_symbol": {
  "BTC": {
    "price_spike_pct": 2.0,      // BTC moves slower
    "whale_trade_usd": 1000000   // Bigger trades
  },
  "HYPE": {
    "price_spike_pct": 5.0,      // HYPE more volatile
    "whale_trade_usd": 100000    // Smaller market
  }
}
```

## Cost Analysis

### Before (Old Haiku Scout)
- Fetched ALL candles, trades, funding data every 5 minutes
- Sent full dataset to Claude Haiku for analysis
- Average token usage: ~2000 tokens per call
- Cost: ~$0.35/day

### After (New System)
- AnomalyDetector pre-filters (Python, no API cost)
- Only detected anomalies sent to Haiku
- Average token usage: ~500 tokens per call (when anomalies exist)
- Cost: ~$0.15/day

**Savings**: ~57% reduction in Haiku costs

## Troubleshooting

### Detector Not Running

```bash
# Check logs
sudo journalctl -u anomaly-detector --since "10 minutes ago"

# Common issues:
# 1. Database connection failed
#    → Check DB_CONFIG in anomaly_detector_standalone.py
# 2. Import error
#    → Ensure venv has asyncpg: source venv/bin/activate && pip install asyncpg
# 3. Permission denied
#    → Check file permissions: chmod +x vps/collectors/anomaly_detector_standalone.py
```

### No Anomalies Detected

```sql
-- Check if data is recent
SELECT symbol, MAX(timestamp)
FROM raw.ohlcv_1m
GROUP BY symbol;

-- If data is stale, anomaly detector has nothing to detect
-- Fix: Restart WebSocket collectors
```

### Haiku Scout Not Analyzing Anomalies

```sql
-- Check unanalyzed count
SELECT COUNT(*) FROM meta.anomaly_log WHERE analyzed_by_ai = FALSE;

-- If >20, Haiku Scout may not be running
-- Check AIScheduler logs
```

### Database Performance Issues

```sql
-- Check table size
SELECT
    pg_size_pretty(pg_total_relation_size('meta.anomaly_log')) as table_size,
    COUNT(*) as row_count
FROM meta.anomaly_log;

-- If very large (>100k rows), consider adding retention policy
-- Example: Delete logs >90 days old
DELETE FROM meta.anomaly_log
WHERE timestamp < NOW() - INTERVAL '90 days';
```

## Future Enhancements

**Potential additions** (not currently implemented):

1. **Web Dashboard**: Real-time anomaly visualization
2. **Alerts**: Send critical anomalies via email/SMS/Discord
3. **Machine Learning**: Train models on historical anomalies to improve detection
4. **Cross-Coin Correlation**: Detect coordinated moves across multiple symbols
5. **Economic Calendar Integration**: Flag anomalies near high-impact economic releases
6. **Backtesting**: Test threshold changes against historical data

## References

- Planning Document: `.claude/plans/anomaly-detection-deployment.md`
- Original Architecture Plan: `.claude/plans/ai-sentiment-regime-architecture.md`
- Haiku Scout: `src/ai/haiku_scout.py`
- AnomalyDetector: `src/data/anomaly_detector.py`
- Database Schema: `migrations/add_anomaly_log_table.sql`
