"""FRED economic release tracking configuration."""

# High-impact economic releases to track
# Format: {release_id: {name, frequency, impact_level}}
FRED_RELEASES = {
    10: {
        "name": "Employment Situation (NFP)",
        "frequency": "monthly",
        "impact": "HIGH",
        "typical_time": "08:30 EST",  # 13:30 UTC
    },
    21: {
        "name": "Consumer Price Index (CPI)",
        "frequency": "monthly",
        "impact": "HIGH",
        "typical_time": "08:30 EST",
    },
    53: {
        "name": "Gross Domestic Product",
        "frequency": "quarterly",
        "impact": "HIGH",
        "typical_time": "08:30 EST",
    },
    18: {
        "name": "FOMC Statement",
        "frequency": "8x per year",
        "impact": "EXTREME",
        "typical_time": "14:00 EST",  # 19:00 UTC
    },
    46: {
        "name": "Producer Price Index (PPI)",
        "frequency": "monthly",
        "impact": "MEDIUM",
        "typical_time": "08:30 EST",
    },
    50: {
        "name": "Retail Sales",
        "frequency": "monthly",
        "impact": "MEDIUM",
        "typical_time": "08:30 EST",
    },
    54: {
        "name": "Initial Claims",
        "frequency": "weekly",
        "impact": "LOW",
        "typical_time": "08:30 EST",
    },
}

# Impact levels for filtering
IMPACT_LEVELS = {
    "EXTREME": 4,
    "HIGH": 3,
    "MEDIUM": 2,
    "LOW": 1
}

# Minimum impact level to trigger blackout
MIN_BLACKOUT_IMPACT = "MEDIUM"
