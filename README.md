# Hybrid AI/Crypto Trading System v2.1

A three-tier AI-powered cryptocurrency futures trading system combining Freqtrade's deterministic execution with Claude AI intelligence (Haiku → Sonnet → Opus) for market regime classification.

## Key Features

- **Three-Tier AI Architecture**: Haiku (anomaly detection) → Sonnet (tactical adjustments) → Opus (strategic forecasting)
- **Dual Classification**: Separate Direction (Bullish/Bearish/Rangebound) and Volatility (Low/Med/High/Extreme) regimes
- **Cost-Optimized News**: RSS feeds + Haiku sentiment analysis (~$3-5/month vs $200/month for CryptoPanic)
- **Economic Awareness**: FRED/ALFRED integration for macro event tracking
- **Fail-Safe Defaults**: All components have graceful degradation paths

## Trading Scope

- **Exchange**: Aster DEX (decentralized futures)
- **Pairs**: BTC/USDT, ASTER/USDT, SOL/USDT, BNB/USDT, ZEC/USDT
- **Direction**: Long and short (symmetric)
- **Timeframe**: 5-minute candles, intraday focus

## Architecture

```
Intelligence Layer (AI Tiers)
    ↓
Context Bridge (regime.json, daily_activity.json, oracle_memory.json)
    ↓
Execution Layer (Freqtrade + Risk Manager)
    ↓
Data Layer (Aster DEX, CoinAPI, FRED, RSS)
```

## Quick Start

### 1. Environment Setup

```bash
# Clone repository
cd C:\Users\Treemolo\Desktop\Crypto_Bot

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configuration

```bash
# Copy environment template
cp .env.example .env

# Edit .env with your API keys
nano .env
```

### 3. Initialize Databases

```bash
python -m src.utils.init_databases
```

### 4. Run Tests

```bash
pytest tests/
```

### 5. Paper Trading

```bash
# Set ENABLE_LIVE_TRADING=false in .env
python -m src.main
```

## Project Structure

```
├── config/              # Configuration files
├── src/
│   ├── data/            # Data layer (Aster, CoinAPI, FRED, RSS)
│   ├── intelligence/    # AI tiers (Haiku, Sonnet, Opus)
│   ├── execution/       # Freqtrade adapter & risk manager
│   ├── strategy/        # HybridStrategy implementation
│   └── utils/           # Utilities (schemas, logger, scheduler)
├── state/               # Live regime state (gitignored)
├── logs/                # System logs (gitignored)
├── data/                # SQLite databases (gitignored)
└── tests/               # Unit and integration tests
```

## Cost Budget

| Component | Monthly Cost |
|-----------|--------------|
| AI API (Haiku + Sonnet + Opus) | ~$35-50 |
| VPS | ~$20-30 |
| CoinAPI | ~$10-15 |
| FRED API | Free |
| RSS Feeds | Free |
| **Total** | **~$65-95** |

## Development Phases

- [x] Phase 0: Foundation & Setup (2 days)
- [ ] Phase 1: Data Layer (5 days)
- [ ] Phase 2: Intelligence Layer (6 days)
- [ ] Phase 3: Execution Layer (4 days)
- [ ] Phase 4: Integration & Testing (4 days)
- [ ] Phase 5: Deployment (7+ days)

## Documentation

- `docs/Architect.md` - Full architecture specification v2.1
- `docs/aster_futures_api.md` - Aster DEX API documentation
- `docs/COINAPI_for_indexes.md` - CoinAPI volatility indexes

## License

MIT License

## Disclaimer

This software is for educational purposes only. Cryptocurrency trading involves substantial risk of loss. Use at your own risk.
