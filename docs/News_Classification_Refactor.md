# News Classification Refactor - Pre-Filtering Architecture

## Overview

The news classification system has been refactored to match the anomaly detection pattern: **pre-filter data before Haiku Scout's main cycle**.

## Architecture Change

### Before (Old Pattern)
```
RSS Collector (every 5min) → Stores raw news → sentiment.news_events
                                                        ↓
Haiku Scout (every 5min) → Fetches ALL news → Makes 10-20 API calls per cycle → Classifies each
```

**Problems**:
- Haiku Scout cycle takes 1-2 minutes just for news
- 10-20 separate API calls every 5 minutes
- Expensive and slow
- Inconsistent with market anomaly detection pattern

### After (New Pattern)
```
RSS Collector V2 (every 5min at :04) → Fetches news → Classifies with Haiku → Stores with classification
                                                                                        ↓
                                                                  sentiment.news_events (pre-classified)
                                                                                        ↓
Haiku Scout (every 5min at :05) → Queries analyzed_by_haiku=FALSE → Adds to anomaly assessment
```

**Benefits**:
- Haiku Scout cycle <10 seconds (just queries database)
- News classification happens during collection (parallel to data updates)
- Consistent architecture across ALL data sources
- Clear separation: Collection vs. Analysis

---

## Components

### 1. Updated Database Schema

**File**: `migrations/add_news_analyzed_tracking.sql`

**New Column**: `analyzed_by_haiku BOOLEAN DEFAULT FALSE`

```sql
-- Tracks whether Haiku Scout has assessed this news in its 5-minute cycle
ALTER TABLE sentiment.news_events
ADD COLUMN IF NOT EXISTS analyzed_by_haiku BOOLEAN DEFAULT FALSE;

-- Index for efficient querying
CREATE INDEX IF NOT EXISTS idx_news_analyzed_by_haiku
    ON sentiment.news_events(analyzed_by_haiku, published_at DESC)
    WHERE analyzed_by_haiku = FALSE AND sentiment_score IS NOT NULL;
```

**Purpose**: Prevents re-analyzing same news in multiple Haiku Scout cycles

### 2. RSS Collector V2 (with Haiku Classification)

**File**: `vps/collectors/rss_news_collector_v2.py`

**Key Changes**:
- Added `NewsClassifier` class that wraps Claude Haiku API
- Classifies each NEW article immediately when collecting
- Stores sentiment, relevance, urgency, escalation flag in database
- Sets `analyzed_by_haiku = FALSE` for Haiku Scout to pick up

**Flow**:
1. Fetch RSS feeds (5 sources, parallel)
2. Filter crypto-relevant articles
3. Check for duplicates
4. **NEW**: Classify with Haiku (async API call)
5. Store with full classification data
6. Ready for Haiku Scout to query

**API Usage**: 1 Haiku call per NEW article (not per total article)

### 3. Updated Haiku Scout

**File**: `src/ai/haiku_scout.py`

**Key Changes**:
- `scan_and_classify_news()` now queries database instead of calling API
- Fetches `analyzed_by_haiku = FALSE` news from last 24 hours
- Checks escalation criteria using pre-classified data
- Marks news as `analyzed_by_haiku = TRUE` after assessment

**No longer needed**:
- `classify_news_item()` method (kept for backward compatibility but unused)
- Individual Haiku API calls during main cycle
- RSSClient fetch during Haiku cycle

---

## Deployment

### Prerequisites
- VPS with existing RSS collector running
- Database schema needs migration
- Anthropic API key configured

### Step 1: Run Database Migration

```bash
# SSH to VPS
ssh ubuntu@<vps-ip>

# Connect to database
psql -U crypto_bot -d crypto_trading

# Run migration
\i /opt/crypto_bot/migrations/add_news_analyzed_tracking.sql

# Verify column exists
\d sentiment.news_events

# Expected to see:
# analyzed_by_haiku | boolean | | default false
```

### Step 2: Stop Old RSS Collector

```bash
sudo systemctl stop rss-news-collector
sudo systemctl disable rss-news-collector
```

### Step 3: Deploy New RSS Collector V2

```bash
cd /opt/crypto_bot
git pull origin main

# Update systemd service to use v2
sudo nano /etc/systemd/system/rss-news-collector.service
```

**Update ExecStart line**:
```ini
ExecStart=/opt/crypto_bot/venv/bin/python3 /opt/crypto_bot/vps/collectors/rss_news_collector_v2.py
```

**Ensure Anthropic API key is available**:
```bash
# Check if config/settings.py has ANTHROPIC_API_KEY
grep ANTHROPIC_API_KEY /opt/crypto_bot/config/settings.py

# If not, add to environment or settings file
```

### Step 4: Restart Services

```bash
# Reload systemd
sudo systemctl daemon-reload

# Start new RSS collector
sudo systemctl start rss-news-collector
sudo systemctl enable rss-news-collector

# Check status
sudo systemctl status rss-news-collector

# View logs
sudo journalctl -u rss-news-collector -f
```

### Step 5: Verify News Classification

**Check logs for classification activity**:
```bash
sudo journalctl -u rss-news-collector --since "10 minutes ago" | grep "Classified:"
```

**Expected output**:
```
Classified: Bitcoin Price Hits New High... (sentiment=0.75, urgency=MEDIUM, escalate=False)
Classified: SEC Approves Crypto ETF... (sentiment=0.85, urgency=HIGH, escalate=True)
```

**Check database**:
```sql
-- Connect to database
psql -U crypto_bot -d crypto_trading

-- Check recently classified news
SELECT
    title,
    sentiment_score,
    urgency,
    escalated,
    analyzed_by_haiku,
    classified_at
FROM sentiment.news_events
WHERE classified_at > NOW() - INTERVAL '1 hour'
ORDER BY classified_at DESC
LIMIT 10;
```

**Expected results**:
- `sentiment_score` should be populated (not NULL)
- `urgency` should be LOW/MEDIUM/HIGH/BREAKING
- `analyzed_by_haiku` should be FALSE (initially)
- `classified_at` should be recent

### Step 6: Restart Haiku Scout (if running)

```bash
# If Haiku Scout is running as a service
sudo systemctl restart haiku-scout

# OR if part of AIScheduler
sudo systemctl restart ai-scheduler
```

### Step 7: Monitor Full Flow

**Wait 5-10 minutes**, then check:

```sql
-- Check if Haiku Scout is marking news as assessed
SELECT
    COUNT(*) FILTER (WHERE analyzed_by_haiku = TRUE) as assessed_count,
    COUNT(*) FILTER (WHERE analyzed_by_haiku = FALSE) as pending_count
FROM sentiment.news_events
WHERE classified_at > NOW() - INTERVAL '1 day';
```

**Expected**:
- `pending_count` should be low (0-5) if Haiku Scout is running
- `assessed_count` should increase over time

---

## Verification Queries

### Check News Collection Rate
```sql
SELECT
    DATE_TRUNC('hour', classified_at) as hour,
    COUNT(*) as articles_classified
FROM sentiment.news_events
WHERE classified_at > NOW() - INTERVAL '24 hours'
GROUP BY hour
ORDER BY hour DESC;
```

### Check Sentiment Distribution
```sql
SELECT
    CASE
        WHEN sentiment_score < -0.5 THEN 'Very Bearish'
        WHEN sentiment_score < 0 THEN 'Bearish'
        WHEN sentiment_score = 0 THEN 'Neutral'
        WHEN sentiment_score < 0.5 THEN 'Bullish'
        ELSE 'Very Bullish'
    END as sentiment_category,
    COUNT(*) as count
FROM sentiment.news_events
WHERE classified_at > NOW() - INTERVAL '24 hours'
GROUP BY sentiment_category
ORDER BY count DESC;
```

### Check Escalation Rate
```sql
SELECT
    urgency,
    COUNT(*) as total,
    COUNT(*) FILTER (WHERE escalated = TRUE) as escalated_count
FROM sentiment.news_events
WHERE classified_at > NOW() - INTERVAL '24 hours'
GROUP BY urgency
ORDER BY urgency;
```

### Check Haiku Scout Assessment
```sql
SELECT
    analyzed_by_haiku,
    COUNT(*) as count
FROM sentiment.news_events
WHERE classified_at > NOW() - INTERVAL '24 hours'
GROUP BY analyzed_by_haiku;
```

---

## Cost Analysis

### Before (Old System)
- RSS Collector: No API costs (just storage)
- Haiku Scout: 10-20 API calls every 5 minutes
  - 10-20 calls × 12 cycles/hour × 24 hours = **2,880-5,760 calls/day**
  - At ~300 tokens/call = **~1M tokens/day** = **~$0.25/day** (input only)

### After (New System)
- RSS Collector V2: 1 API call per NEW article
  - Typical: 20-40 NEW articles/day (after deduplication)
  - At ~300 tokens/call = **~10k tokens/day** = **~$0.002/day**
- Haiku Scout: Database query only (no API cost)

**Total Savings**: ~$0.25/day → $0.002/day = **99% reduction in news classification costs**

**Why?**
- Old system re-classified same articles multiple times
- New system only classifies each article once when first seen
- Database queries are free vs. API calls

---

## Troubleshooting

### Problem: RSS Collector Not Classifying

**Symptoms**: `sentiment_score` is NULL in database

**Check**:
```bash
# View logs
sudo journalctl -u rss-news-collector -f

# Look for errors like:
# "Error classifying article"
# "Anthropic API error"
```

**Solutions**:
1. Verify API key is set in `config/settings.py`
2. Check network connectivity to Anthropic API
3. Verify asyncpg is installed: `source venv/bin/activate && pip list | grep asyncpg`

### Problem: Haiku Scout Not Querying News

**Symptoms**: `analyzed_by_haiku` stays FALSE

**Check**:
```bash
# Check Haiku Scout logs
sudo journalctl -u haiku-scout -f
# OR
sudo journalctl -u ai-scheduler -f

# Look for:
# "Retrieved X pre-classified news items"
```

**Solutions**:
1. Verify Haiku Scout is running
2. Check database migration ran successfully
3. Verify `analyzed_by_haiku` column exists

### Problem: Duplicate News Items

**Symptoms**: Same article classified multiple times

**Check**:
```sql
SELECT title, COUNT(*)
FROM sentiment.news_events
WHERE classified_at > NOW() - INTERVAL '1 day'
GROUP BY title
HAVING COUNT(*) > 1
ORDER BY COUNT(*) DESC;
```

**Solution**: RSS collector has URL hash deduplication, but similar titles from different sources may be classified separately. This is expected behavior.

### Problem: High API Costs

**Symptoms**: More API calls than expected

**Check**:
```sql
-- Count classifications per hour
SELECT
    DATE_TRUNC('hour', classified_at) as hour,
    COUNT(*) as classifications,
    SUM(haiku_cost_tokens) as total_tokens
FROM sentiment.news_events
WHERE classified_at > NOW() - INTERVAL '24 hours'
GROUP BY hour
ORDER BY hour DESC;
```

**If >100 classifications/hour**:
- Check for aggressive RSS feed updates
- Verify deduplication is working (url_hash uniqueness)
- Adjust collection interval if needed

---

## Rollback Plan

If new system has issues, rollback:

```bash
# Stop V2 collector
sudo systemctl stop rss-news-collector

# Edit systemd service back to V1
sudo nano /etc/systemd/system/rss-news-collector.service

# Change ExecStart to:
ExecStart=/opt/crypto_bot/venv/bin/python3 /opt/crypto_bot/vps/collectors/rss_news_collector.py

# Restart
sudo systemctl daemon-reload
sudo systemctl start rss-news-collector

# Revert Haiku Scout changes (git revert)
git revert HEAD  # Reverts last commit
```

---

## Next Steps (Optional Future Enhancements)

1. **Batch Classification**: Classify multiple articles in single API call
   - Send 5-10 articles per API request
   - Reduce API overhead further

2. **Sentiment Trend Analysis**: Track sentiment changes over time
   - Add to Opus research data
   - Detect sentiment shifts (e.g., negative → positive)

3. **Source Quality Scoring**: Weight news by source reliability
   - Cointelegraph may be more reliable than Blockzeit
   - Adjust relevance scores based on source

4. **News Summaries for Opus**: Daily digest of classified news
   - "Today's news: 60% bullish, 3 BREAKING events"
   - Include in Opus strategic forecast

---

## References

- Anomaly Detection System: `docs/Anomaly_Detection_System.md`
- Original Haiku Scout: `src/ai/haiku_scout.py`
- RSS Collector V2: `vps/collectors/rss_news_collector_v2.py`
- Database Schema: `vps/schema_news_economics.sql`
