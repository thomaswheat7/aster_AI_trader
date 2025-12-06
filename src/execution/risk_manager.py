"""
Risk Manager - Regime-Aware Position Sizing and Risk Control

Reads regime state from Context Bridge and calculates:
- Position sizes based on volatility regime
- Stop-loss levels based on ATR and volatility
- Trading permissions (no-go zones, emergency exits)
- Drawdown management and circuit breakers
"""

import structlog
from typing import Dict, Optional, Tuple
from datetime import datetime, timedelta
from enum import Enum

from src.context import ContextBridge, DirectionRegime, VolatilityRegime

logger = structlog.get_logger()


class DrawdownState(str, Enum):
    """Drawdown protection states"""
    NORMAL = "normal"          # < 5% drawdown
    WARNING = "warning"        # 5-10% drawdown
    DEFENSIVE = "defensive"    # 10-15% drawdown
    CRITICAL = "critical"      # 15-20% drawdown
    SHUTDOWN = "shutdown"      # > 20% drawdown


class RiskManager:
    """
    Risk Manager - Regime-Aware Position Sizing

    Reads regime.json and calculates risk parameters for trading.
    Does NOT execute trades - only provides risk calculations.
    """

    # Base position size as % of account (before modifiers)
    BASE_POSITION_SIZE_PCT = 0.02  # 2% per trade

    # Volatility-based position size modifiers
    VOLATILITY_SIZE_MODIFIERS = {
        VolatilityRegime.LOW: 1.5,      # 3% position (2% * 1.5)
        VolatilityRegime.MED: 1.0,      # 2% position (2% * 1.0)
        VolatilityRegime.HIGH: 0.5,     # 1% position (2% * 0.5)
        VolatilityRegime.EXTREME: 0.25, # 0.5% position (2% * 0.25)
    }

    # Volatility-based stop-loss multipliers (× ATR)
    VOLATILITY_STOP_MULTIPLIERS = {
        VolatilityRegime.LOW: 1.5,      # Tighter stops in low vol
        VolatilityRegime.MED: 2.0,      # Normal stops
        VolatilityRegime.HIGH: 2.5,     # Wider stops in high vol
        VolatilityRegime.EXTREME: 3.0,  # Very wide stops
    }

    # Confidence-based position size scaling
    MIN_CONFIDENCE_TO_TRADE = 0.3
    CONFIDENCE_SIZE_SCALING = True  # Scale position size with confidence

    # Drawdown thresholds
    DRAWDOWN_THRESHOLDS = {
        DrawdownState.WARNING: 0.05,    # 5%
        DrawdownState.DEFENSIVE: 0.10,  # 10%
        DrawdownState.CRITICAL: 0.15,   # 15%
        DrawdownState.SHUTDOWN: 0.20,   # 20%
    }

    # Max positions per side
    MAX_LONG_POSITIONS = 3
    MAX_SHORT_POSITIONS = 3

    def __init__(self, context_bridge: Optional[ContextBridge] = None):
        """
        Initialize Risk Manager.

        Args:
            context_bridge: Context bridge instance
        """
        self.bridge = context_bridge or ContextBridge()
        self.drawdown_state = DrawdownState.NORMAL
        self.current_drawdown = 0.0
        self.peak_equity = 0.0

        logger.info("Risk Manager initialized")

    # ========================================================================
    # TRADING PERMISSIONS
    # ========================================================================

    def can_trade(self, symbol: str = "BTC/USDT", side: Optional[str] = None) -> Tuple[bool, str]:
        """
        Check if trading is allowed based on regime state.

        Args:
            symbol: Trading pair
            side: "LONG" or "SHORT" (optional, checks both if None)

        Returns:
            Tuple of (can_trade: bool, reason: str)
        """
        regime = self.bridge.read_regime()
        if not regime:
            return False, "No regime state found"

        # Check if regime is stale (>15 minutes old)
        if regime.is_stale():
            return False, f"Regime state stale ({regime.age_minutes():.1f} min old)"

        # Check emergency exit flag
        if regime.global_state.emergency_exit:
            return False, "Emergency exit active"

        # Check no-go flag (trading suspended)
        if regime.global_state.no_go_active:
            return False, "Trading suspended (no-go active)"

        # Check escalation status
        if regime.escalation_status.active:
            return False, f"Escalation active: {regime.escalation_status.type.value if regime.escalation_status.type else 'Unknown'}"

        # Check confidence threshold
        if regime.global_state.regime_confidence < self.MIN_CONFIDENCE_TO_TRADE:
            return False, f"Confidence too low ({regime.global_state.regime_confidence:.2f} < {self.MIN_CONFIDENCE_TO_TRADE})"

        # Check economic blackout
        if regime.economic_context and regime.economic_context.trading_blackout:
            return False, "Economic event blackout active"

        # Check drawdown state
        if self.drawdown_state == DrawdownState.SHUTDOWN:
            return False, f"Drawdown shutdown ({self.current_drawdown * 100:.1f}%)"

        # Check pair-specific permissions
        pair_key = symbol.replace("/", "")
        if pair_key in regime.pair_states:
            pair_state = regime.pair_states[pair_key]

            if side == "LONG" and pair_state.veto_longs:
                return False, f"Longs vetoed for {symbol}"

            if side == "SHORT" and pair_state.veto_shorts:
                return False, f"Shorts vetoed for {symbol}"

        return True, "OK"

    # ========================================================================
    # POSITION SIZING
    # ========================================================================

    def calculate_position_size(
        self,
        symbol: str,
        account_balance: float,
        current_price: float,
        atr: float,
        side: str = "LONG"
    ) -> Dict[str, float]:
        """
        Calculate position size based on regime and risk parameters.

        Args:
            symbol: Trading pair
            account_balance: Account balance in quote currency
            current_price: Current market price
            atr: Average True Range (for stop-loss calculation)
            side: "LONG" or "SHORT"

        Returns:
            Dictionary with:
            - position_size_quote: Position size in quote currency (USDT)
            - position_size_base: Position size in base currency (BTC)
            - position_size_pct: Position size as % of account
            - stop_loss_price: Recommended stop-loss price
            - stop_loss_pct: Stop-loss distance as % from entry
        """
        regime = self.bridge.read_regime()
        if not regime:
            logger.error("No regime state found")
            return self._zero_position()

        # Start with base position size
        base_size_pct = self.BASE_POSITION_SIZE_PCT

        # Apply volatility modifier
        vol_modifier = self.VOLATILITY_SIZE_MODIFIERS.get(
            regime.global_state.volatility_regime, 1.0
        )
        size_pct = base_size_pct * vol_modifier

        # Apply confidence scaling
        if self.CONFIDENCE_SIZE_SCALING:
            confidence = regime.global_state.regime_confidence
            size_pct *= confidence

        # Apply pair-specific modifier
        pair_key = symbol.replace("/", "")
        if pair_key in regime.pair_states:
            pair_state = regime.pair_states[pair_key]
            size_pct *= pair_state.position_size_modifier

        # Apply drawdown scaling
        size_pct *= self._get_drawdown_size_modifier()

        # Calculate position sizes
        position_size_quote = account_balance * size_pct
        position_size_base = position_size_quote / current_price

        # Calculate stop-loss
        stop_loss_price, stop_loss_pct = self._calculate_stop_loss(
            current_price, atr, regime.global_state.volatility_regime, side
        )

        logger.info(
            "Position size calculated",
            symbol=symbol,
            size_pct=f"{size_pct * 100:.2f}%",
            position_quote=f"${position_size_quote:.2f}",
            position_base=f"{position_size_base:.6f}",
            stop_loss=f"${stop_loss_price:.2f}",
            volatility=regime.global_state.volatility_regime.value,
            confidence=regime.global_state.regime_confidence
        )

        return {
            "position_size_quote": position_size_quote,
            "position_size_base": position_size_base,
            "position_size_pct": size_pct,
            "stop_loss_price": stop_loss_price,
            "stop_loss_pct": stop_loss_pct
        }

    def _calculate_stop_loss(
        self,
        entry_price: float,
        atr: float,
        volatility_regime: VolatilityRegime,
        side: str
    ) -> Tuple[float, float]:
        """
        Calculate stop-loss price based on ATR and volatility.

        Args:
            entry_price: Entry price
            atr: Average True Range
            volatility_regime: Current volatility regime
            side: "LONG" or "SHORT"

        Returns:
            Tuple of (stop_loss_price, stop_loss_pct)
        """
        # Get volatility-based ATR multiplier
        atr_multiplier = self.VOLATILITY_STOP_MULTIPLIERS.get(volatility_regime, 2.0)

        # Calculate stop distance
        stop_distance = atr * atr_multiplier

        # Calculate stop price
        if side.upper() == "LONG":
            stop_loss_price = entry_price - stop_distance
            stop_loss_pct = -stop_distance / entry_price
        else:  # SHORT
            stop_loss_price = entry_price + stop_distance
            stop_loss_pct = stop_distance / entry_price

        return stop_loss_price, stop_loss_pct

    def _get_drawdown_size_modifier(self) -> float:
        """Get position size modifier based on drawdown state."""
        modifiers = {
            DrawdownState.NORMAL: 1.0,
            DrawdownState.WARNING: 0.75,
            DrawdownState.DEFENSIVE: 0.5,
            DrawdownState.CRITICAL: 0.25,
            DrawdownState.SHUTDOWN: 0.0
        }
        return modifiers.get(self.drawdown_state, 1.0)

    def _zero_position(self) -> Dict[str, float]:
        """Return zero position (no trade)."""
        return {
            "position_size_quote": 0.0,
            "position_size_base": 0.0,
            "position_size_pct": 0.0,
            "stop_loss_price": 0.0,
            "stop_loss_pct": 0.0
        }

    # ========================================================================
    # DRAWDOWN MANAGEMENT
    # ========================================================================

    def update_drawdown(self, current_equity: float) -> DrawdownState:
        """
        Update drawdown state based on current equity.

        Args:
            current_equity: Current account equity

        Returns:
            Current drawdown state
        """
        # Update peak equity
        if current_equity > self.peak_equity:
            self.peak_equity = current_equity

        # Calculate drawdown
        if self.peak_equity > 0:
            self.current_drawdown = (self.peak_equity - current_equity) / self.peak_equity
        else:
            self.current_drawdown = 0.0

        # Determine drawdown state
        if self.current_drawdown >= self.DRAWDOWN_THRESHOLDS[DrawdownState.SHUTDOWN]:
            new_state = DrawdownState.SHUTDOWN
        elif self.current_drawdown >= self.DRAWDOWN_THRESHOLDS[DrawdownState.CRITICAL]:
            new_state = DrawdownState.CRITICAL
        elif self.current_drawdown >= self.DRAWDOWN_THRESHOLDS[DrawdownState.DEFENSIVE]:
            new_state = DrawdownState.DEFENSIVE
        elif self.current_drawdown >= self.DRAWDOWN_THRESHOLDS[DrawdownState.WARNING]:
            new_state = DrawdownState.WARNING
        else:
            new_state = DrawdownState.NORMAL

        # Log state changes
        if new_state != self.drawdown_state:
            logger.warning(
                "Drawdown state changed",
                old_state=self.drawdown_state.value,
                new_state=new_state.value,
                drawdown_pct=f"{self.current_drawdown * 100:.2f}%",
                peak_equity=f"${self.peak_equity:.2f}",
                current_equity=f"${current_equity:.2f}"
            )

        self.drawdown_state = new_state
        return self.drawdown_state

    def reset_drawdown_tracking(self, initial_equity: float):
        """
        Reset drawdown tracking (e.g., at start of trading period).

        Args:
            initial_equity: Starting equity
        """
        self.peak_equity = initial_equity
        self.current_drawdown = 0.0
        self.drawdown_state = DrawdownState.NORMAL

        logger.info("Drawdown tracking reset", initial_equity=f"${initial_equity:.2f}")

    # ========================================================================
    # EXPOSURE CALCULATIONS
    # ========================================================================

    def get_max_exposure_modifier(self) -> float:
        """
        Get maximum exposure modifier based on regime confidence.

        Returns:
            Exposure multiplier (0.0 to 1.0)
        """
        regime = self.bridge.read_regime()
        if not regime:
            return 0.0

        # Scale exposure with confidence
        confidence = regime.global_state.regime_confidence
        return min(1.0, confidence * 1.2)  # 1.2x multiplier allows up to 100% at 0.83+ confidence

    def should_reduce_exposure(self) -> Tuple[bool, str]:
        """
        Check if exposure should be reduced based on regime/news/economic events.

        Returns:
            Tuple of (should_reduce: bool, reason: str)
        """
        regime = self.bridge.read_regime()
        if not regime:
            return True, "No regime state"

        # Check for high-urgency news
        if regime.news_context and regime.news_context.sentiment_24h:
            if regime.news_context.sentiment_24h.breaking_count > 0:
                return True, f"{regime.news_context.sentiment_24h.breaking_count} breaking news items"

        # Check for upcoming economic events
        if regime.economic_context and regime.economic_context.next_high_impact_release:
            release = regime.economic_context.next_high_impact_release
            if release.hours_until < 1.0:  # Within 1 hour
                return True, f"{release.name} in {release.hours_until * 60:.0f} minutes"

        # Check confidence drop
        if regime.global_state.regime_confidence < 0.4:
            return True, f"Low confidence ({regime.global_state.regime_confidence:.2f})"

        return False, "OK"
