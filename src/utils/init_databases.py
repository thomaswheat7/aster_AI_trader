"""Initialize SQLite databases with schemas."""
import sqlite3
from pathlib import Path
import sys

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from config.settings import settings


def init_market_data_db():
    """Initialize market_data.db."""
    db_path = settings.DB_PATHS["market_data"]
    print(f"Initializing {db_path}...")

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # OHLCV table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS ohlcv (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            symbol VARCHAR(20) NOT NULL,
            interval VARCHAR(10) NOT NULL,
            open_time DATETIME NOT NULL,
            open DECIMAL(18, 8),
            high DECIMAL(18, 8),
            low DECIMAL(18, 8),
            close DECIMAL(18, 8),
            volume DECIMAL(18, 8),
            close_time DATETIME,
            UNIQUE(symbol, interval, open_time)
        )
    """)

    # Funding rates table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS funding_rates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            symbol VARCHAR(20) NOT NULL,
            funding_time DATETIME NOT NULL,
            funding_rate DECIMAL(8, 6),
            UNIQUE(symbol, funding_time)
        )
    """)

    # Indexes
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_ohlcv_symbol_time ON ohlcv(symbol, open_time DESC)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_funding_symbol_time ON funding_rates(symbol, funding_time DESC)")

    conn.commit()
    conn.close()
    print("✓ market_data.db initialized")


def init_sentiment_db():
    """Initialize sentiment.db."""
    db_path = settings.DB_PATHS["sentiment"]
    print(f"Initializing {db_path}...")

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # News items table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS news_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source VARCHAR(50) NOT NULL,
            title TEXT NOT NULL,
            summary TEXT,
            url TEXT UNIQUE,
            url_hash VARCHAR(64) NOT NULL,
            published_at DATETIME NOT NULL,
            fetched_at DATETIME DEFAULT CURRENT_TIMESTAMP,

            -- Haiku classification
            processed BOOLEAN DEFAULT FALSE,
            sentiment_score DECIMAL(4, 3),
            relevance_score DECIMAL(4, 3),
            urgency VARCHAR(20),
            affected_assets TEXT,
            one_line_summary TEXT,

            -- Escalation tracking
            escalated BOOLEAN DEFAULT FALSE,
            escalation_reason TEXT,
            escalation_model VARCHAR(50),
            escalation_response TEXT,
            escalated_at DATETIME,

            processed_at DATETIME,
            haiku_cost_tokens INTEGER
        )
    """)

    # Indexes
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_news_published ON news_items(published_at DESC)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_news_urgency ON news_items(urgency, published_at DESC)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_news_unprocessed ON news_items(processed, fetched_at)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_news_escalated ON news_items(escalated, escalated_at DESC)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_news_url_hash ON news_items(url_hash)")

    conn.commit()
    conn.close()
    print("✓ sentiment.db initialized")


def init_econ_db():
    """Initialize econ.db."""
    db_path = settings.DB_PATHS["econ"]
    print(f"Initializing {db_path}...")

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # Economic releases table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS economic_releases (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            release_id INTEGER NOT NULL,
            release_name VARCHAR(100) NOT NULL,
            scheduled_time DATETIME NOT NULL,
            impact_level VARCHAR(20) NOT NULL,
            actual_value DECIMAL(18, 8),
            expected_value DECIMAL(18, 8),
            previous_value DECIMAL(18, 8),
            released_at DATETIME,
            UNIQUE(release_id, scheduled_time)
        )
    """)

    # Indexes
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_econ_scheduled ON economic_releases(scheduled_time)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_econ_impact ON economic_releases(impact_level, scheduled_time)")

    conn.commit()
    conn.close()
    print("✓ econ.db initialized")


def init_performance_db():
    """Initialize performance.db."""
    db_path = settings.DB_PATHS["performance"]
    print(f"Initializing {db_path}...")

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # Trades table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS trades (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            trade_id VARCHAR(100) UNIQUE,
            symbol VARCHAR(20) NOT NULL,
            side VARCHAR(10) NOT NULL,
            entry_price DECIMAL(18, 8),
            exit_price DECIMAL(18, 8),
            quantity DECIMAL(18, 8),
            entry_time DATETIME,
            exit_time DATETIME,
            pnl DECIMAL(18, 8),
            direction_regime VARCHAR(20),
            volatility_regime VARCHAR(20),
            regime_confidence DECIMAL(4, 3)
        )
    """)

    # AI accuracy table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS ai_accuracy (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            analysis_id VARCHAR(100) UNIQUE,
            model VARCHAR(20) NOT NULL,
            timestamp DATETIME NOT NULL,
            direction_prediction VARCHAR(20),
            volatility_prediction VARCHAR(20),
            direction_correct BOOLEAN,
            volatility_correct BOOLEAN,
            confidence DECIMAL(4, 3)
        )
    """)

    # Indexes
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_trades_symbol ON trades(symbol, entry_time DESC)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_trades_regime ON trades(direction_regime, volatility_regime)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_ai_model ON ai_accuracy(model, timestamp DESC)")

    conn.commit()
    conn.close()
    print("✓ performance.db initialized")


def main():
    """Initialize all databases."""
    print("\n=== Initializing Databases ===\n")

    # Ensure data directory exists
    settings.DATA_DIR.mkdir(parents=True, exist_ok=True)

    # Initialize all databases
    init_market_data_db()
    init_sentiment_db()
    init_econ_db()
    init_performance_db()

    print("\n✓ All databases initialized successfully!\n")


if __name__ == "__main__":
    main()
