"""Central configuration management."""
import os
from pathlib import Path
from typing import Dict
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Project root directory
PROJECT_ROOT = Path(__file__).parent.parent


class Settings(BaseSettings):
    """Application settings."""

    # Environment
    ENVIRONMENT: str = "development"
    LOG_LEVEL: str = "INFO"

    # Exchange Selection
    EXCHANGE_NAME: str = "hyperliquid"  # "aster" or "hyperliquid"

    # Aster DEX Configuration
    ASTER_API_KEY: str = ""
    ASTER_API_SECRET: str = ""
    ASTER_BASE_URL: str = "https://fapi.asterdex.com"
    ASTER_WS_URL: str = "wss://fstream.asterdex.com"

    # Hyperliquid Configuration
    HYPERLIQUID_PRIVATE_KEY: str = ""  # Ethereum private key (0x...)
    HYPERLIQUID_TESTNET: bool = True   # Use testnet by default
    HYPERLIQUID_BASE_URL: str = ""     # Optional custom URL

    # AI API
    ANTHROPIC_API_KEY: str = ""

    # Data Sources
    COINAPI_API_KEY: str = ""
    FRED_API_KEY: str = ""

    # Notifications
    TELEGRAM_BOT_TOKEN: str = ""
    TELEGRAM_CHAT_ID: str = ""

    # Trading Configuration
    MAX_POSITION_PCT: float = 0.10
    MAX_DRAWDOWN_PCT: float = 0.12
    ENABLE_LIVE_TRADING: bool = False

    # Cost Tracking
    MONTHLY_AI_BUDGET_USD: float = 50.00

    # File Paths
    STATE_DIR: Path = PROJECT_ROOT / "state"
    LOGS_DIR: Path = PROJECT_ROOT / "logs"
    DATA_DIR: Path = PROJECT_ROOT / "data"

    # Database Paths
    @property
    def DB_PATHS(self) -> Dict[str, str]:
        return {
            "market_data": str(self.DATA_DIR / "market_data.db"),
            "performance": str(self.DATA_DIR / "performance.db"),
            "sentiment": str(self.DATA_DIR / "sentiment.db"),
            "econ": str(self.DATA_DIR / "econ.db"),
        }

    # State File Paths
    @property
    def REGIME_FILE(self) -> Path:
        return self.STATE_DIR / "regime.json"

    @property
    def DAILY_ACTIVITY_FILE(self) -> Path:
        return self.STATE_DIR / "daily_activity.json"

    @property
    def ORACLE_MEMORY_FILE(self) -> Path:
        return self.STATE_DIR / "oracle_memory.json"

    class Config:
        env_file = ".env"
        case_sensitive = True


# Global settings instance
settings = Settings()


def ensure_directories():
    """Create necessary directories if they don't exist."""
    settings.STATE_DIR.mkdir(parents=True, exist_ok=True)
    settings.LOGS_DIR.mkdir(parents=True, exist_ok=True)
    (settings.LOGS_DIR / "archive").mkdir(parents=True, exist_ok=True)
    settings.DATA_DIR.mkdir(parents=True, exist_ok=True)


# Create directories on import
ensure_directories()
