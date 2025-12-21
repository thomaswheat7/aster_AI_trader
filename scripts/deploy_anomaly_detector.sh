#!/bin/bash
# Deploy Anomaly Detector to VPS
# Run this script from the VPS after pulling latest code

set -e  # Exit on error

echo "==================================================================="
echo "Anomaly Detector Deployment Script"
echo "==================================================================="

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check if running on VPS
if [ ! -d "/opt/crypto_bot" ]; then
    echo -e "${RED}Error: /opt/crypto_bot not found. Run this script on the VPS.${NC}"
    exit 1
fi

cd /opt/crypto_bot

echo -e "${GREEN}Step 1: Activating virtual environment${NC}"
source venv/bin/activate

echo -e "${GREEN}Step 2: Installing dependencies${NC}"
pip install -q asyncpg

echo -e "${GREEN}Step 3: Running database migration${NC}"
psql -U crypto_bot -d crypto_trading -f migrations/add_anomaly_log_table.sql

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓ Database migration successful${NC}"
else
    echo -e "${YELLOW}⚠ Migration may have already been applied${NC}"
fi

echo -e "${GREEN}Step 4: Verifying anomaly_log table${NC}"
psql -U crypto_bot -d crypto_trading -c "\d meta.anomaly_log" > /dev/null 2>&1

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓ anomaly_log table exists${NC}"
else
    echo -e "${RED}✗ anomaly_log table not found${NC}"
    exit 1
fi

echo -e "${GREEN}Step 5: Setting up systemd service${NC}"
sudo cp vps/systemd/anomaly-detector.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable anomaly-detector

echo -e "${GREEN}Step 6: Starting anomaly detector${NC}"
sudo systemctl restart anomaly-detector

# Wait a moment for service to start
sleep 2

echo -e "${GREEN}Step 7: Checking service status${NC}"
sudo systemctl status anomaly-detector --no-pager -l

echo ""
echo -e "${GREEN}Step 8: Tailing logs (Ctrl+C to exit)${NC}"
echo "You can also check logs later with: sudo journalctl -u anomaly-detector -f"
echo ""

sleep 2
sudo journalctl -u anomaly-detector -f --since "1 minute ago"
