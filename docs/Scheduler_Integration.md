# AI Trading System Scheduler

## Overview

The AI Scheduler is the orchestration layer that coordinates the three-tier AI intelligence system. It ensures proper timing, handles escalation paths, and tracks execution statistics.

## Architecture

```
┌──────────────────────────────────────────────────────────────┐
│                      AIScheduler                              │
│  (Orchestrates all AI tiers with proper timing)              │
└────────┬──────────────┬─────────────────┬────────────────────┘
         │              │                 │
         ▼              ▼                 ▼
┌─────────────┐  ┌─────────────┐  ┌─────────────┐
│Haiku Scout  │  │Sonnet       │  │Opus         │
│(Every 5 min)│  │Tactician    │  │Strategist   │
│             │──▶│(Every 30min)│──▶│(Every 12hr) │
│• Anomaly    │  │• Confidence │  │• Regime     │
│  detection  │  │  adjustment │  │  setting    │
│• News       │  │• Escalation │  │• Direction  │
│  sentiment  │  │  decision   │  │• Volatility │
│• Escalation │  │             │  │• Reflection │
└─────────────┘  └─────────────┘  └─────────────┘
```

## Scheduling

### Tier 1: Haiku Scout
- **Frequency**: Every 5 minutes
- **Purpose**: Detect market anomalies and classify news sentiment
- **Escalates to**: Sonnet Tactician (when anomalies detected)

**Trigger**: `IntervalTrigger(minutes=5)`

### Tier 2: Sonnet Tactician
- **Frequency**: Every 30 minutes + on Haiku escalations
- **Purpose**: Tactical confidence adjustments (±0.5 max)
- **Escalates to**: Opus Strategist (when regime change needed)

**Trigger**: `IntervalTrigger(minutes=30)` + dynamic escalations

### Tier 3: Opus Strategist
- **Frequency**: Every 12 hours at 05:00 & 17:00 UTC + on Sonnet escalations
- **Purpose**: Strategic regime setting (direction + volatility)
- **Reflects on**: Past predictions (12 hours after making them)

**Trigger**: `CronTrigger(hour='5,17', minute='0', timezone='UTC')` + dynamic escalations

## Escalation Paths

### Haiku → Sonnet
Triggers when:
- Price spike > 2% in 5 min or > 4% in 15 min
- Volume surge > 3x average
- Funding rate extreme (>±0.05%)
- CAPIVIX spike > 15%
- Breaking news detected
- Economic release within 30 minutes

### Sonnet → Opus
Triggers when:
- Confidence adjustment needed > ±0.5
- Direction regime change needed
- Volatility regime change needed
- Confidence would drop below 0.3
- Major market-moving news requiring strategic reassessment

## Usage

### Running the System

**Simple start**:
```bash
python main.py
```

**Direct scheduler import**:
```python
import asyncio
from src.execution import run_scheduler

asyncio.run(run_scheduler())
```

### Programmatic Control

```python
from src.execution import AIScheduler

# Create scheduler
scheduler = AIScheduler()

# Initialize system (runs Opus if no regime exists)
await scheduler.initialize_system()

# Start scheduled execution
scheduler.start()

# Get status
status = scheduler.get_status()
print(status)

# Manually trigger a tier
await scheduler.run_now('haiku')  # or 'sonnet' or 'opus'

# Stop scheduler
scheduler.stop()
```

### Status Monitoring

```python
status = scheduler.get_status()

# Returns:
{
    'running': True,
    'jobs': [
        {
            'id': 'haiku_scout',
            'name': 'Haiku Scout - Anomaly Detection',
            'next_run': '2025-12-07 05:05:00'
        },
        # ... more jobs
    ],
    'last_runs': {
        'haiku': '2025-12-07 05:00:15',
        'sonnet': '2025-12-07 05:00:20',
        'opus': '2025-12-07 05:00:30'
    },
    'escalation_stats': {
        'haiku_to_sonnet': 12,
        'sonnet_to_opus': 3,
        'total_runs': {
            'haiku': 288,  # 12 hours * 12 per hour
            'sonnet': 24,  # 12 hours * 2 per hour
            'opus': 2      # 12 hours / 12 hour intervals
        }
    }
}
```

## Initialization Behavior

When the system starts:

1. **Check for existing regime**:
   - If regime exists and < 12 hours old: Continue with existing
   - If regime exists and > 12 hours old: Refresh with Opus
   - If no regime exists: Run Opus immediately

2. **Start scheduler**: Begin interval-based execution

3. **Log status**: Report every hour on the hour

## Error Handling

The scheduler is designed to be resilient:

- **Individual tier failures**: Logged but don't stop the scheduler
- **API errors**: Counted and escalated if threshold exceeded
- **Network issues**: Caught and logged, retried on next cycle
- **Shutdown signals**: Graceful cleanup with `SIGINT` and `SIGTERM` handlers

## Testing

### Offline Tests
```bash
python test_scheduler.py
```

Tests:
- Scheduler initialization
- Job configuration
- Status reporting
- Lifecycle (start/stop)
- Escalation tracking

### Integration Tests
Run a single cycle of each tier manually:
```python
scheduler = AIScheduler()
await scheduler.initialize_system()

# Run single cycles
await scheduler.run_now('haiku')
await scheduler.run_now('sonnet')
await scheduler.run_now('opus')
```

## Logging

The scheduler uses structured logging (structlog):

```python
# Example log output
2025-12-07 05:00:00 [info] Starting Haiku Scout cycle
2025-12-07 05:00:15 [info] Haiku Scout cycle complete anomalies=3 escalated=True
2025-12-07 05:00:16 [warning] Haiku Scout escalating to Sonnet anomalies=3 reasons=['Price spike', 'Volume surge', 'News breaking']
2025-12-07 05:00:17 [info] Starting Sonnet Tactician cycle
2025-12-07 05:00:30 [info] Sonnet Tactician cycle complete adjusted=True escalated=False
```

## Production Deployment

### Systemd Service (Linux)

Create `/etc/systemd/system/crypto-bot.service`:

```ini
[Unit]
Description=AI Crypto Trading Bot
After=network.target

[Service]
Type=simple
User=cryptobot
WorkingDirectory=/opt/crypto_bot
ExecStart=/opt/crypto_bot/venv/bin/python main.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Enable and start:
```bash
sudo systemctl enable crypto-bot
sudo systemctl start crypto-bot
sudo systemctl status crypto-bot
```

### Docker Deployment

```dockerfile
FROM python:3.12-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["python", "main.py"]
```

Build and run:
```bash
docker build -t crypto-bot .
docker run -d --name crypto-bot --restart unless-stopped crypto-bot
```

### Process Manager (PM2)

```bash
pm2 start main.py --interpreter python --name crypto-bot
pm2 save
pm2 startup
```

## Monitoring

### Health Checks

Monitor the scheduler health:

```python
# Check if scheduler is responsive
status = scheduler.get_status()
assert status['running'] is True

# Check last execution times
for tier, last_run in status['last_runs'].items():
    if last_run:
        last_run_time = datetime.fromisoformat(last_run)
        age = (datetime.utcnow() - last_run_time).total_seconds()

        # Alert if too old
        if tier == 'haiku' and age > 600:  # 10 minutes
            print(f"ALERT: Haiku not run for {age}s")
        elif tier == 'sonnet' and age > 3600:  # 1 hour
            print(f"ALERT: Sonnet not run for {age}s")
        elif tier == 'opus' and age > 43200:  # 12 hours
            print(f"ALERT: Opus not run for {age}s")
```

### Metrics Collection

Track key metrics:

```python
stats = scheduler.escalation_stats

metrics = {
    'escalation_rate_haiku_sonnet': stats['haiku_to_sonnet'] / max(stats['total_runs']['haiku'], 1),
    'escalation_rate_sonnet_opus': stats['sonnet_to_opus'] / max(stats['total_runs']['sonnet'], 1),
    'total_haiku_runs': stats['total_runs']['haiku'],
    'total_sonnet_runs': stats['total_runs']['sonnet'],
    'total_opus_runs': stats['total_runs']['opus']
}
```

## Troubleshooting

### Scheduler Won't Start
- Check APScheduler is installed: `pip list | grep APScheduler`
- Verify Python version: Requires Python 3.10+
- Check log files for errors

### Jobs Not Executing
- Verify scheduler is running: `status['running']` should be `True`
- Check job list: `status['jobs']` should have 3 entries
- Look for exceptions in logs

### Escalations Not Working
- Check Haiku Scout is detecting anomalies
- Verify Context Bridge is writing properly
- Ensure all AI components have valid API keys

### High Memory Usage
- Context bridges create multiple instances
- Consider singleton pattern for shared resources
- Monitor with: `ps aux | grep python`

## Future Enhancements

Planned improvements:
- [ ] Web dashboard for real-time monitoring
- [ ] Prometheus metrics export
- [ ] Slack/Discord notifications for escalations
- [ ] Database persistence for execution history
- [ ] Dynamic scheduling based on market conditions
- [ ] Backtesting mode (replay historical data)
- [ ] Multi-exchange parallel execution

## Files

- `src/execution/scheduler.py` - Main scheduler implementation
- `test_scheduler.py` - Scheduler tests
- `main.py` - Entry point for production
- `src/execution/__init__.py` - Package exports

## Dependencies

- **apscheduler**: Job scheduling framework
- **asyncio**: Async execution
- **structlog**: Structured logging
- **anthropic**: Claude API (for AI tiers)

## Conclusion

The AI Scheduler provides robust orchestration for the three-tier intelligence system, ensuring proper timing, escalation paths, and fault tolerance. It's production-ready and can run indefinitely with proper monitoring.
