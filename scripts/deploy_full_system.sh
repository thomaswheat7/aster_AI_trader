#!/bin/bash
# Full System Deployment Script
# Deploys both anomaly detector and RSS collector V2 to VPS
# Run this on the VPS: bash scripts/deploy_full_system.sh

set -e  # Exit on error

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}==================================================================="
echo "Full System Deployment: Anomaly Detection + News Classification V2"
echo -e "===================================================================${NC}"

# Check if running on VPS
if [ ! -d "/opt/crypto_bot" ]; then
    echo -e "${RED}Error: /opt/crypto_bot not found. Run this script on the VPS.${NC}"
    exit 1
fi

cd /opt/crypto_bot

echo ""
echo -e "${GREEN}Step 1: Pulling latest code from repository${NC}"
git pull origin main

echo ""
echo -e "${GREEN}Step 2: Activating virtual environment${NC}"
source venv/bin/activate

echo ""
echo -e "${GREEN}Step 3: Installing/updating dependencies${NC}"
pip install -q asyncpg anthropic

echo ""
echo -e "${GREEN}Step 4: Running database migrations${NC}"
echo -e "${YELLOW}  - Creating meta.anomaly_log table${NC}"
psql -U crypto_bot -d crypto_trading -f migrations/add_anomaly_log_table.sql 2>&1 | grep -v "already exists" || true

echo -e "${YELLOW}  - Adding analyzed_by_haiku tracking${NC}"
psql -U crypto_bot -d crypto_trading -f migrations/add_news_analyzed_tracking.sql 2>&1 | grep -v "already exists" || true

echo ""
echo -e "${GREEN}Step 5: Verifying database schema${NC}"
psql -U crypto_bot -d crypto_trading -c "\d meta.anomaly_log" > /dev/null 2>&1 && echo -e "${GREEN}  ✓ meta.anomaly_log exists${NC}" || echo -e "${RED}  ✗ meta.anomaly_log missing${NC}"

psql -U crypto_bot -d crypto_trading -c "SELECT column_name FROM information_schema.columns WHERE table_schema='sentiment' AND table_name='news_events' AND column_name='analyzed_by_haiku'" | grep -q "analyzed_by_haiku" && echo -e "${GREEN}  ✓ analyzed_by_haiku column exists${NC}" || echo -e "${RED}  ✗ analyzed_by_haiku column missing${NC}"

echo ""
echo -e "${GREEN}Step 6: Setting up Anomaly Detector systemd service${NC}"
sudo cp vps/systemd/anomaly-detector.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable anomaly-detector
echo -e "${GREEN}  ✓ Anomaly detector service enabled${NC}"

echo ""
echo -e "${GREEN}Step 7: Updating RSS News Collector to V2${NC}"

# Check if old RSS collector service exists
if systemctl is-active --quiet rss-news-collector; then
    echo -e "${YELLOW}  - Stopping old RSS collector${NC}"
    sudo systemctl stop rss-news-collector
fi

# Update systemd service to use V2
echo -e "${YELLOW}  - Updating systemd service configuration${NC}"
sudo sed -i 's|rss_news_collector\.py|rss_news_collector_v2.py|g' /etc/systemd/system/rss-news-collector.service
sudo systemctl daemon-reload
echo -e "${GREEN}  ✓ RSS collector updated to V2${NC}"

echo ""
echo -e "${GREEN}Step 8: Starting all services${NC}"
echo -e "${YELLOW}  - Starting anomaly detector${NC}"
sudo systemctl restart anomaly-detector
sleep 2

echo -e "${YELLOW}  - Starting RSS news collector V2${NC}"
sudo systemctl restart rss-news-collector
sleep 2

echo ""
echo -e "${GREEN}Step 9: Checking service status${NC}"
echo ""
echo -e "${BLUE}--- Anomaly Detector Status ---${NC}"
sudo systemctl status anomaly-detector --no-pager -l | head -15

echo ""
echo -e "${BLUE}--- RSS News Collector V2 Status ---${NC}"
sudo systemctl status rss-news-collector --no-pager -l | head -15

echo ""
echo -e "${GREEN}Step 10: Verifying data collection (waiting 30 seconds)${NC}"
sleep 30

echo ""
echo -e "${BLUE}Checking for recent anomalies...${NC}"
ANOMALY_COUNT=$(psql -U crypto_bot -d crypto_trading -t -c "SELECT COUNT(*) FROM meta.anomaly_log WHERE timestamp > NOW() - INTERVAL '10 minutes'" | tr -d ' ')
echo -e "  Anomalies detected in last 10 minutes: ${GREEN}${ANOMALY_COUNT}${NC}"

echo ""
echo -e "${BLUE}Checking for classified news...${NC}"
NEWS_COUNT=$(psql -U crypto_bot -d crypto_trading -t -c "SELECT COUNT(*) FROM sentiment.news_events WHERE classified_at > NOW() - INTERVAL '10 minutes' AND sentiment_score IS NOT NULL" | tr -d ' ')
echo -e "  News items classified in last 10 minutes: ${GREEN}${NEWS_COUNT}${NC}"

echo ""
echo -e "${GREEN}==================================================================="
echo "Deployment Complete!"
echo -e "===================================================================${NC}"

echo ""
echo -e "${YELLOW}Next Steps:${NC}"
echo "1. Monitor anomaly detector: sudo journalctl -u anomaly-detector -f"
echo "2. Monitor RSS collector: sudo journalctl -u rss-news-collector -f"
echo "3. Check anomaly logs: psql -U crypto_bot -d crypto_trading -c 'SELECT * FROM meta.anomaly_log ORDER BY timestamp DESC LIMIT 10;'"
echo "4. Check news classification: psql -U crypto_bot -d crypto_trading -c 'SELECT title, sentiment_score, urgency FROM sentiment.news_events WHERE classified_at > NOW() - INTERVAL '\''1 hour'\'' ORDER BY classified_at DESC LIMIT 10;'"

echo ""
echo -e "${BLUE}Press Ctrl+C to exit, or wait for live logs...${NC}"
sleep 3

echo ""
echo -e "${GREEN}Tailing anomaly detector logs (Ctrl+C to exit):${NC}"
sudo journalctl -u anomaly-detector -u rss-news-collector -f
