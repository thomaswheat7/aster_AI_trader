"""AI escalation thresholds and trading parameters."""

# Haiku Scout Thresholds
HAIKU_THRESHOLDS = {
    # Market anomaly thresholds
    "price_5m_pct": 2.0,           # >2% price move in 5 minutes
    "price_15m_pct": 4.0,          # >4% price move in 15 minutes
    "volume_multiplier": 3.0,      # 3x the 20-period average volume
    "capivix_increase_pct": 15.0,  # >15% increase in CAPIVIX
    "funding_rate_abs": 0.0005,    # ±0.05% funding rate

    # News escalation thresholds
    "news_sentiment_negative": -0.7,
    "news_sentiment_positive": 0.8,
    "news_relevance_min": 0.6,
    "news_relevance_high": 0.8,
}

# Sonnet Tactician Bounds
SONNET_BOUNDS = {
    "max_adjustment": 0.5,         # Maximum ±0.5 confidence adjustment
    "min_confidence": 0.3,         # Escalate if confidence would drop below this
    "news_impact_escalate": 8,     # Impact score 1-10 that triggers Opus escalation
}

# Opus Strategist Parameters
OPUS_PARAMS = {
    "oracle_memory_days": 10,      # Rolling window for self-reflection
    "oracle_memory_max_entries": 20,
    "schedule_hours_utc": [5, 17], # 05:00 and 17:00 UTC
}

# Economic Calendar
ECONOMIC_BLACKOUT = {
    "minutes_before_release": 30,
    "minutes_after_release": 0,    # Resume immediately after release
}

# High-Impact FRED Release IDs
HIGH_IMPACT_RELEASES = {
    10: {"name": "Employment Situation (NFP)", "impact": "HIGH"},
    21: {"name": "Consumer Price Index (CPI)", "impact": "HIGH"},
    53: {"name": "Gross Domestic Product", "impact": "HIGH"},
    18: {"name": "FOMC Statement", "impact": "EXTREME"},
    46: {"name": "Producer Price Index", "impact": "MEDIUM"},
}

# Position Sizing by Volatility Regime
POSITION_SIZE_MULTIPLIERS = {
    "LOW": 1.0,      # 100% of base size
    "MED": 0.75,     # 75% of base size
    "HIGH": 0.50,    # 50% of base size
    "EXTREME": 0.25  # 25% of base size
}

# Stop-Loss ATR Multipliers by Volatility Regime
STOP_LOSS_ATR_MULTIPLIERS = {
    "LOW": 1.5,
    "MED": 2.0,
    "HIGH": 3.0,
    "EXTREME": 4.0
}

# Circuit Breaker Thresholds
CIRCUIT_BREAKERS = {
    "daily_loss_warning": 0.03,    # 3% - reduce position sizes
    "daily_loss_halt": 0.05,       # 5% - halt trading
    "consecutive_losses": 5,        # Halt after 5 consecutive losses
}

# Trading Pairs
TRADING_PAIRS = [
    "BTC/USDT",
    "ASTER/USDT",
    "SOL/USDT",
    "BNB/USDT",
    "ZEC/USDT"
]

# Escalation Timeout
ESCALATION_TIMEOUT_MINUTES = 2
