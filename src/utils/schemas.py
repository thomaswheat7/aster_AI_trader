"""Pydantic schemas for type-safe data validation."""
from pydantic import BaseModel, Field
from typing import Optional, Dict, List
from datetime import datetime
from enum import Enum


# ============================================================================
# REGIME ENUMS
# ============================================================================

class DirectionRegime(str, Enum):
    """Market direction classification."""
    BULLISH = "BULLISH"
    BEARISH = "BEARISH"
    RANGEBOUND = "RANGEBOUND"


class VolatilityRegime(str, Enum):
    """Market volatility classification."""
    LOW = "LOW"
    MED = "MED"
    HIGH = "HIGH"
    EXTREME = "EXTREME"


class EscalationType(str, Enum):
    """Types of escalation triggers."""
    MARKET_ANOMALY = "MARKET_ANOMALY"
    NEWS = "NEWS"
    ECONOMIC_EVENT = "ECONOMIC_EVENT"


class Urgency(str, Enum):
    """News urgency levels."""
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    BREAKING = "BREAKING"


# ============================================================================
# ESCALATION
# ============================================================================

class EscalationStatus(BaseModel):
    """Escalation state tracking."""
    active: bool = False
    type: Optional[EscalationType] = None
    triggered_at: Optional[datetime] = None
    timeout_at: Optional[datetime] = None
    reason: Optional[str] = None


# ============================================================================
# REGIME STATE
# ============================================================================

class GlobalState(BaseModel):
    """Global market regime state."""
    direction_regime: DirectionRegime
    volatility_regime: VolatilityRegime
    regime_confidence: float = Field(ge=0.0, le=1.0)
    opus_baseline_confidence: float = Field(ge=0.0, le=1.0)
    no_go_active: bool = False
    emergency_exit: bool = False


class PairState(BaseModel):
    """Per-pair trading state."""
    bias: str  # "LONG", "SHORT", "NEUTRAL"
    bias_strength: float = Field(ge=0.0, le=1.0)
    position_size_modifier: float = Field(ge=0.25, le=1.0)
    veto_longs: bool = False
    veto_shorts: bool = False


class VolatilityContext(BaseModel):
    """Volatility metrics context."""
    capivix_btc: Optional[float] = None
    atr_percent_5m: Optional[float] = None
    funding_rate_btc: Optional[float] = None


class EconomicRelease(BaseModel):
    """Economic release information."""
    name: str
    time: datetime
    hours_until: float
    impact: str


class EconomicContext(BaseModel):
    """Economic calendar context."""
    next_high_impact_release: Optional[EconomicRelease] = None
    trading_blackout: bool = False


class NewsEscalation(BaseModel):
    """News escalation information."""
    timestamp: datetime
    headline_summary: str
    impact_level: str
    regime_adjustment: Optional[float] = None


class NewsSentiment24h(BaseModel):
    """24-hour news sentiment summary."""
    avg_sentiment: float
    breaking_count: int = 0
    high_urgency_count: int = 0


class NewsContext(BaseModel):
    """News sentiment context."""
    last_escalation: Optional[Dict] = None
    sentiment_24h: NewsSentiment24h = Field(default_factory=lambda: NewsSentiment24h(avg_sentiment=0.0))


class RegimeState(BaseModel):
    """Complete regime state (regime.json schema)."""
    updated_at: datetime
    updated_by: str  # 'haiku', 'sonnet', 'opus'
    staleness_threshold_minutes: int = 15
    escalation_status: EscalationStatus
    global_state: GlobalState
    pair_states: Dict[str, PairState] = Field(default_factory=dict)
    volatility_context: VolatilityContext = Field(default_factory=VolatilityContext)
    economic_context: EconomicContext = Field(default_factory=EconomicContext)
    news_context: NewsContext = Field(default_factory=NewsContext)


# ============================================================================
# NEWS
# ============================================================================

class HaikuNewsClassification(BaseModel):
    """Haiku's classification of a news item."""
    sentiment: float = Field(ge=-1.0, le=1.0)
    relevance: float = Field(ge=0.0, le=1.0)
    urgency: Urgency
    assets: List[str]
    escalate: bool
    escalation_reason: Optional[str] = None
    one_line_summary: str


class NewsItem(BaseModel):
    """News item from RSS feed."""
    id: Optional[int] = None
    source: str
    title: str
    summary: Optional[str] = None
    url: str
    url_hash: str
    published_at: datetime
    fetched_at: datetime = Field(default_factory=datetime.utcnow)

    # Classification
    processed: bool = False
    classification: Optional[HaikuNewsClassification] = None

    # Escalation
    escalated: bool = False
    escalation_response: Optional[Dict] = None
    escalated_at: Optional[datetime] = None
    haiku_cost_tokens: Optional[int] = None


# ============================================================================
# AI RESPONSES
# ============================================================================

class SonnetTacticalResponse(BaseModel):
    """Sonnet's tactical assessment response."""
    confidence_adjustment: float = Field(ge=-0.5, le=0.5)
    reasoning: str
    escalate_to_opus: bool
    escalation_reason: Optional[str] = None
    key_factors: List[str]


class SonnetNewsResponse(BaseModel):
    """Sonnet's news deep dive response."""
    impact_assessment: int = Field(ge=1, le=10)
    regime_adjustment_needed: bool
    confidence_adjustment: float = Field(ge=-0.5, le=0.5)
    recommended_action: str  # "REDUCE_EXPOSURE", "HALT_TRADING", "MONITOR", "NO_ACTION"
    escalate_to_opus: bool
    analysis: str


class OpusForecast(BaseModel):
    """Opus strategic forecast."""
    direction_regime: DirectionRegime
    volatility_regime: VolatilityRegime
    confidence: float = Field(ge=0.0, le=1.0)
    key_thesis: str
    major_risks: List[str]
    self_critique: str
    news_impact_summary: Optional[str] = None


# ============================================================================
# MARKET DATA
# ============================================================================

class OHLCVData(BaseModel):
    """OHLCV candlestick data."""
    symbol: str
    interval: str
    open_time: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float
    close_time: Optional[datetime] = None


class FundingRate(BaseModel):
    """Futures funding rate."""
    symbol: str
    funding_time: datetime
    funding_rate: float


# ============================================================================
# TRADING
# ============================================================================

class Trade(BaseModel):
    """Trade record."""
    trade_id: str
    symbol: str
    side: str  # "BUY", "SELL"
    entry_price: float
    exit_price: Optional[float] = None
    quantity: float
    entry_time: datetime
    exit_time: Optional[datetime] = None
    pnl: Optional[float] = None
    direction_regime: DirectionRegime
    volatility_regime: VolatilityRegime
    regime_confidence: float


# ============================================================================
# ORACLE MEMORY
# ============================================================================

class OracleMemoryEntry(BaseModel):
    """Single entry in Opus oracle memory."""
    analysis_id: str
    timestamp: datetime
    prediction: OpusForecast
    outcome: Dict  # {direction_correct: bool, volatility_correct: bool}
    accuracy_score: float
    sonnet_accuracy_summary: Optional[str] = None
    news_impact_summary: Optional[str] = None
