"""
Context Bridge Schemas

Pydantic models for regime state, daily activity logs, and oracle memory.
These schemas define the structure of the context files that bridge the AI
intelligence layer with the execution layer.
"""

from pydantic import BaseModel, Field, field_validator
from typing import Optional, Dict, List
from datetime import datetime
from enum import Enum


# ============================================================================
# ENUMS
# ============================================================================

class DirectionRegime(str, Enum):
    """Market direction classification"""
    BULLISH = "BULLISH"
    BEARISH = "BEARISH"
    RANGEBOUND = "RANGEBOUND"


class VolatilityRegime(str, Enum):
    """Market volatility classification"""
    LOW = "LOW"
    MED = "MED"
    HIGH = "HIGH"
    EXTREME = "EXTREME"


class Bias(str, Enum):
    """Trading pair bias"""
    LONG = "LONG"
    SHORT = "SHORT"
    NEUTRAL = "NEUTRAL"


class Urgency(str, Enum):
    """News urgency level"""
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    BREAKING = "BREAKING"


class AIModel(str, Enum):
    """AI model that updated the regime"""
    HAIKU = "haiku"
    SONNET = "sonnet"
    OPUS = "opus"


class EscalationType(str, Enum):
    """Type of escalation"""
    MARKET_ANOMALY = "market_anomaly"
    NEWS_EVENT = "news_event"
    ECONOMIC_RELEASE = "economic_release"
    VOLATILITY_SPIKE = "volatility_spike"


# ============================================================================
# NEWS SCHEMAS
# ============================================================================

class HaikuNewsClassification(BaseModel):
    """Haiku's classification of a news item"""
    sentiment: float = Field(ge=-1.0, le=1.0, description="Sentiment score from -1 (bearish) to 1 (bullish)")
    relevance: float = Field(ge=0.0, le=1.0, description="Relevance to trading from 0 to 1")
    urgency: Urgency = Field(description="Urgency level")
    assets: List[str] = Field(default_factory=list, description="Affected asset symbols")
    escalate: bool = Field(description="Whether to escalate to Sonnet")
    escalation_reason: Optional[str] = Field(None, description="Reason for escalation")
    one_line_summary: str = Field(description="One-line summary of the news")


class NewsItem(BaseModel):
    """News item with optional Haiku classification"""
    id: Optional[int] = None
    source: str
    title: str
    summary: Optional[str] = None
    url: str
    published_at: datetime
    classification: Optional[HaikuNewsClassification] = None


# ============================================================================
# REGIME STATE SCHEMAS
# ============================================================================

class EscalationStatus(BaseModel):
    """Current escalation state"""
    active: bool = False
    type: Optional[EscalationType] = None
    triggered_at: Optional[datetime] = None
    timeout_at: Optional[datetime] = None
    reason: Optional[str] = None


class GlobalState(BaseModel):
    """Global market regime state"""
    direction_regime: DirectionRegime
    volatility_regime: VolatilityRegime
    regime_confidence: float = Field(ge=0.0, le=1.0)
    opus_baseline_confidence: float = Field(ge=0.0, le=1.0)
    no_go_active: bool = False
    emergency_exit: bool = False


class PairState(BaseModel):
    """Per-trading-pair state"""
    bias: Bias
    bias_strength: float = Field(ge=0.0, le=1.0)
    position_size_modifier: float = Field(ge=0.25, le=1.0)
    veto_longs: bool = False
    veto_shorts: bool = False

    @field_validator('position_size_modifier')
    @classmethod
    def validate_position_size(cls, v: float) -> float:
        """Ensure position size is within allowed range"""
        if v < 0.25 or v > 1.0:
            raise ValueError("position_size_modifier must be between 0.25 and 1.0")
        return v


class VolatilityContext(BaseModel):
    """Current volatility metrics"""
    capivix_btc: Optional[float] = None
    atr_percent_5m: Optional[float] = None
    funding_rate_btc: Optional[float] = None


class EconomicContext(BaseModel):
    """Economic calendar context"""

    class HighImpactRelease(BaseModel):
        """Details of upcoming high-impact release"""
        name: str
        time: datetime
        hours_until: float

    next_high_impact_release: Optional[HighImpactRelease] = None
    trading_blackout: bool = False


class NewsContext(BaseModel):
    """News sentiment context"""

    class LastEscalation(BaseModel):
        """Last news escalation details"""
        timestamp: datetime
        headline_summary: str
        impact_level: str
        regime_adjustment: Optional[float] = None

    class Sentiment24h(BaseModel):
        """24-hour sentiment aggregate"""
        avg_sentiment: float = Field(default=0.0, ge=-1.0, le=1.0)
        breaking_count: int = 0
        high_urgency_count: int = 0

    last_escalation: Optional[LastEscalation] = None
    sentiment_24h: Sentiment24h = Field(default_factory=lambda: NewsContext.Sentiment24h())


class RegimeState(BaseModel):
    """
    Complete regime state (regime.json)

    This is the live state file that the AI intelligence layer writes to
    and the execution layer reads from.
    """
    updated_at: datetime
    updated_by: AIModel
    staleness_threshold_minutes: int = 15

    escalation_status: EscalationStatus = Field(default_factory=EscalationStatus)
    global_state: GlobalState
    pair_states: Dict[str, PairState]
    volatility_context: VolatilityContext = Field(default_factory=VolatilityContext)
    economic_context: EconomicContext = Field(default_factory=EconomicContext)
    news_context: NewsContext = Field(default_factory=NewsContext)

    def is_stale(self) -> bool:
        """Check if regime state is stale"""
        age_minutes = (datetime.utcnow() - self.updated_at).total_seconds() / 60
        return age_minutes > self.staleness_threshold_minutes

    def age_minutes(self) -> float:
        """Get age of regime state in minutes"""
        return (datetime.utcnow() - self.updated_at).total_seconds() / 60


# ============================================================================
# DAILY ACTIVITY LOG SCHEMAS
# ============================================================================

class HaikuAlert(BaseModel):
    """Haiku anomaly alert"""
    timestamp: datetime
    alert_type: str
    details: str
    escalated: bool


class SonnetAdjustment(BaseModel):
    """Sonnet tactical adjustment"""
    timestamp: datetime
    trigger: str
    confidence_delta: float
    rationale: str
    news_influenced: bool = False


class DailyActivityLog(BaseModel):
    """
    Daily activity log (daily_activity.json)

    Resets at 00:00 UTC daily. Provides context chain for Sonnet.
    """
    date: str  # YYYY-MM-DD
    created_at: datetime

    haiku_alerts: List[HaikuAlert] = Field(default_factory=list)
    sonnet_adjustments: List[SonnetAdjustment] = Field(default_factory=list)
    news_escalations: List[NewsItem] = Field(default_factory=list)

    def should_rotate(self) -> bool:
        """Check if daily log should be rotated (new day)"""
        today = datetime.utcnow().strftime("%Y-%m-%d")
        return self.date != today


# ============================================================================
# ORACLE MEMORY SCHEMAS
# ============================================================================

class OpusReflection(BaseModel):
    """Single Opus reflection entry"""
    timestamp: datetime
    analysis_period_hours: int = 12

    # Market performance
    btc_price_change_percent: float
    realized_volatility: float
    funding_rate_avg: float

    # AI performance
    direction_correct: bool
    volatility_correct: bool
    confidence_vs_reality: str  # "overconfident|calibrated|underconfident"

    # News retrospective
    news_escalations_count: int
    news_impact_summary: str

    # Sonnet performance
    sonnet_adjustments_count: int
    sonnet_accuracy_summary: str

    # Self-reflection
    what_went_well: str
    what_to_improve: str
    regime_changes: List[str]


class OracleMemory(BaseModel):
    """
    Oracle memory (oracle_memory.json)

    Rolling 20-day window of Opus reflections for self-improvement.
    """
    updated_at: datetime
    retention_days: int = 20

    reflections: List[OpusReflection] = Field(default_factory=list)

    def add_reflection(self, reflection: OpusReflection) -> None:
        """Add new reflection and maintain rolling window"""
        self.reflections.append(reflection)
        self.updated_at = datetime.utcnow()

        # Keep only last N entries (2 per day * retention_days)
        max_entries = 2 * self.retention_days
        if len(self.reflections) > max_entries:
            self.reflections = self.reflections[-max_entries:]

    def get_recent_accuracy(self, days: int = 3) -> Dict[str, float]:
        """Calculate recent accuracy metrics"""
        recent = self.reflections[-(days * 2):]  # 2 reflections per day

        if not recent:
            return {"direction": 0.0, "volatility": 0.0}

        direction_correct = sum(1 for r in recent if r.direction_correct)
        volatility_correct = sum(1 for r in recent if r.volatility_correct)

        return {
            "direction": direction_correct / len(recent),
            "volatility": volatility_correct / len(recent)
        }
