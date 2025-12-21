# Quick Deployment Guide - Run on VPS

## SSH to VPS
```bash
ssh ubuntu@188.166.208.165
```

## Run This Single Command
```bash
cd /opt/crypto_bot && git pull origin main && bash scripts/deploy_full_system.sh
```

That's it! The script will:
1. Pull latest code
2. Run database migrations
3. Deploy anomaly detector
4. Deploy RSS collector V2
5. Start both services
6. Show you live logs

---

## Manual Step-by-Step (if automated script has issues)

### 1. Pull Code
```bash
cd /opt/crypto_bot
git pull origin main
```

### 2. Activate Virtual Environment
```bash
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install asyncpg anthropic
```

### 4. Run Database Migrations
```bash
psql -U crypto_bot -d crypto_trading -f migrations/add_anomaly_log_table.sql
psql -U crypto_bot -d crypto_trading -f migrations/add_news_analyzed_tracking.sql
```

### 5. Deploy Anomaly Detector
```bash
sudo cp vps/systemd/anomaly-detector.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable anomaly-detector
sudo systemctl start anomaly-detector
```

### 6. Update RSS Collector to V2
```bash
# Update systemd service to use V2
sudo nano /etc/systemd/system/rss-news-collector.service

# Change this line:
# ExecStart=/opt/crypto_bot/venv/bin/python3 /opt/crypto_bot/vps/collectors/rss_news_collector.py
# To this:
# ExecStart=/opt/crypto_bot/venv/bin/python3 /opt/crypto_bot/vps/collectors/rss_news_collector_v2.py

# Save (Ctrl+O, Enter, Ctrl+X)

sudo systemctl daemon-reload
sudo systemctl restart rss-news-collector
```

### 7. Verify Services
```bash
sudo systemctl status anomaly-detector
sudo systemctl status rss-news-collector
```

### 8. Watch Logs
```bash
sudo journalctl -u anomaly-detector -u rss-news-collector -f
```

### 9. Check Database (after 5-10 minutes)
```bash
psql -U crypto_bot -d crypto_trading
```

Then run:
```sql
-- Check anomalies
SELECT COUNT(*) FROM meta.anomaly_log WHERE timestamp > NOW() - INTERVAL '10 minutes';

-- Check classified news
SELECT title, sentiment_score, urgency
FROM sentiment.news_events
WHERE classified_at > NOW() - INTERVAL '10 minutes'
ORDER BY classified_at DESC
LIMIT 5;
```

---

## What You Should See

### Anomaly Detector Logs
```
Anomaly detector connected to database
Running anomaly detection cycle (lookback: 5min)
Detected 3 anomalies in 8.2s
  - PRICE_SPIKE: BTC (MEDIUM)
  - VOLUME_SPIKE: ETH (HIGH)
  - FUNDING_EXTREME: SOL (MEDIUM)
Next detection cycle at 14:05:00 UTC (in 298s)
```

### RSS Collector V2 Logs
```
RSS News Collector with Haiku Classification Starting
Fetching 5 RSS feeds...
Fetched 12 relevant articles from cointelegraph
Classified: Bitcoin Price Hits $45k... (sentiment=0.65, urgency=MEDIUM, escalate=False)
Classified: SEC Approves Crypto ETF... (sentiment=0.85, urgency=HIGH, escalate=True)
Collection complete in 15.3s: 12 classified & stored, 3 duplicates skipped
Next collection at :09 (sleeping 287 seconds)
```

---

## Troubleshooting

### If anomaly detector fails to start
```bash
# Check logs
sudo journalctl -u anomaly-detector --since "5 minutes ago"

# Common fix: ensure asyncpg is installed
source /opt/crypto_bot/venv/bin/activate
pip install asyncpg
sudo systemctl restart anomaly-detector
```

### If RSS collector fails to start
```bash
# Check logs
sudo journalctl -u rss-news-collector --since "5 minutes ago"

# Common fix: ensure anthropic is installed
source /opt/crypto_bot/venv/bin/activate
pip install anthropic
sudo systemctl restart rss-news-collector
```

### If database migrations fail
```bash
# Check if tables exist
psql -U crypto_bot -d crypto_trading -c "\d meta.anomaly_log"
psql -U crypto_bot -d crypto_trading -c "\d sentiment.news_events"

# If migration failed, run manually:
psql -U crypto_bot -d crypto_trading
\i /opt/crypto_bot/migrations/add_anomaly_log_table.sql
\i /opt/crypto_bot/migrations/add_news_analyzed_tracking.sql
\q
```

---

## Success Indicators

After 10 minutes, you should see:

✅ **Anomaly Detector**: 1-5 anomalies detected (depends on market activity)
✅ **RSS Collector**: 10-30 news articles classified
✅ **Database**: Both `meta.anomaly_log` and `sentiment.news_events` have recent entries
✅ **Services**: Both running without errors in logs

---

## Files Changed
- New: `src/data/anomaly_detector.py`
- New: `config/anomaly_thresholds.json`
- New: `vps/collectors/anomaly_detector_standalone.py`
- New: `vps/collectors/rss_news_collector_v2.py`
- New: `migrations/add_anomaly_log_table.sql`
- New: `migrations/add_news_analyzed_tracking.sql`
- Modified: `src/ai/haiku_scout.py`

All code has been pushed to `main` branch.
