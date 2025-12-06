"""
Context Bridge Manager

Manages safe, atomic reads and writes to context files:
- regime.json (live state)
- daily_activity.json (daily log chain)
- oracle_memory.json (10-day rolling window)

All file operations are atomic to prevent corruption from concurrent access.
"""

import json
import os
from pathlib import Path
from typing import Optional, Dict, Any
from datetime import datetime, timedelta
import tempfile
import shutil
import structlog

from src.context.schemas import (
    RegimeState,
    DailyActivityLog,
    OracleMemory,
    AIModel,
    DirectionRegime,
    VolatilityRegime,
    GlobalState,
    PairState,
    Bias,
    OpusReflection,
    HaikuAlert,
    SonnetAdjustment
)

logger = structlog.get_logger()


class ContextBridge:
    """
    Context Bridge for AI-to-Execution communication.

    Provides atomic file operations with staleness checking and daily rotation.
    """

    def __init__(self, data_dir: str = "data/context"):
        """
        Initialize Context Bridge.

        Args:
            data_dir: Directory for context files
        """
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)

        self.regime_path = self.data_dir / "regime.json"
        self.activity_path = self.data_dir / "daily_activity.json"
        self.oracle_path = self.data_dir / "oracle_memory.json"

        logger.info("Context Bridge initialized", data_dir=str(self.data_dir))

    # ========================================================================
    # ATOMIC FILE OPERATIONS
    # ========================================================================

    def _atomic_write(self, file_path: Path, data: Dict[str, Any]) -> None:
        """
        Atomically write JSON data to file.

        Uses temp file + atomic rename to prevent corruption.

        Args:
            file_path: Target file path
            data: Data to write
        """
        # Create temp file in same directory (ensures same filesystem)
        temp_fd, temp_path = tempfile.mkstemp(
            dir=file_path.parent,
            prefix=f".{file_path.name}.",
            suffix=".tmp"
        )

        try:
            # Write to temp file
            with os.fdopen(temp_fd, 'w') as f:
                json.dump(data, f, indent=2, default=str)
                f.flush()
                os.fsync(f.fileno())  # Force write to disk

            # Atomic rename
            shutil.move(temp_path, file_path)

            logger.debug("Atomic write successful", file=str(file_path))

        except Exception as e:
            # Clean up temp file on error
            try:
                os.unlink(temp_path)
            except:
                pass
            raise e

    def _atomic_read(self, file_path: Path) -> Optional[Dict[str, Any]]:
        """
        Atomically read JSON data from file.

        Args:
            file_path: File to read

        Returns:
            Parsed JSON data, or None if file doesn't exist
        """
        if not file_path.exists():
            return None

        try:
            with open(file_path, 'r') as f:
                data = json.load(f)
            return data

        except json.JSONDecodeError as e:
            logger.error("JSON decode error", file=str(file_path), error=str(e))
            return None

        except Exception as e:
            logger.error("File read error", file=str(file_path), error=str(e))
            return None

    # ========================================================================
    # REGIME STATE MANAGEMENT
    # ========================================================================

    def read_regime(self) -> Optional[RegimeState]:
        """
        Read current regime state.

        Returns:
            RegimeState object, or None if not found/invalid
        """
        data = self._atomic_read(self.regime_path)

        if data is None:
            logger.warning("Regime file not found", path=str(self.regime_path))
            return None

        try:
            regime = RegimeState(**data)
            logger.debug("Regime state loaded", age_minutes=regime.age_minutes())
            return regime

        except Exception as e:
            logger.error("Failed to parse regime state", error=str(e))
            return None

    def write_regime(self, regime: RegimeState) -> bool:
        """
        Write regime state atomically.

        Args:
            regime: RegimeState to write

        Returns:
            True if successful
        """
        try:
            # Update timestamp
            regime.updated_at = datetime.utcnow()

            # Convert to dict
            data = regime.model_dump(mode='json')

            # Atomic write
            self._atomic_write(self.regime_path, data)

            logger.info(
                "Regime state updated",
                updated_by=regime.updated_by,
                direction=regime.global_state.direction_regime,
                volatility=regime.global_state.volatility_regime
            )
            return True

        except Exception as e:
            logger.error("Failed to write regime state", error=str(e))
            return False

    def initialize_regime(
        self,
        direction: DirectionRegime = DirectionRegime.RANGEBOUND,
        volatility: VolatilityRegime = VolatilityRegime.MED,
        pairs: Optional[Dict[str, PairState]] = None
    ) -> RegimeState:
        """
        Initialize regime state with default values.

        Args:
            direction: Initial direction regime
            volatility: Initial volatility regime
            pairs: Initial pair states (defaults to BTC/USDT neutral)

        Returns:
            New RegimeState
        """
        if pairs is None:
            pairs = {
                "BTC/USDT": PairState(
                    bias=Bias.NEUTRAL,
                    bias_strength=0.5,
                    position_size_modifier=1.0
                )
            }

        regime = RegimeState(
            updated_at=datetime.utcnow(),
            updated_by=AIModel.OPUS,
            global_state=GlobalState(
                direction_regime=direction,
                volatility_regime=volatility,
                regime_confidence=0.5,
                opus_baseline_confidence=0.5
            ),
            pair_states=pairs
        )

        self.write_regime(regime)
        logger.info("Regime state initialized")

        return regime

    def check_staleness(self) -> Dict[str, Any]:
        """
        Check if regime state is stale.

        Returns:
            Dictionary with staleness info
        """
        regime = self.read_regime()

        if regime is None:
            return {
                "exists": False,
                "stale": True,
                "age_minutes": None,
                "threshold_minutes": None
            }

        return {
            "exists": True,
            "stale": regime.is_stale(),
            "age_minutes": regime.age_minutes(),
            "threshold_minutes": regime.staleness_threshold_minutes
        }

    # ========================================================================
    # DAILY ACTIVITY LOG MANAGEMENT
    # ========================================================================

    def read_daily_activity(self) -> DailyActivityLog:
        """
        Read daily activity log, rotating if needed.

        Returns:
            DailyActivityLog (creates new if doesn't exist or new day)
        """
        data = self._atomic_read(self.activity_path)

        if data is None:
            # Create new log
            return self._create_new_daily_log()

        try:
            log = DailyActivityLog(**data)

            # Check if rotation needed
            if log.should_rotate():
                logger.info("Daily log rotation", old_date=log.date)
                return self._create_new_daily_log()

            return log

        except Exception as e:
            logger.error("Failed to parse daily activity log", error=str(e))
            return self._create_new_daily_log()

    def write_daily_activity(self, log: DailyActivityLog) -> bool:
        """
        Write daily activity log atomically.

        Args:
            log: DailyActivityLog to write

        Returns:
            True if successful
        """
        try:
            data = log.model_dump(mode='json')
            self._atomic_write(self.activity_path, data)

            logger.debug(
                "Daily activity log updated",
                date=log.date,
                haiku_alerts=len(log.haiku_alerts),
                sonnet_adjustments=len(log.sonnet_adjustments)
            )
            return True

        except Exception as e:
            logger.error("Failed to write daily activity log", error=str(e))
            return False

    def _create_new_daily_log(self) -> DailyActivityLog:
        """Create and write new daily activity log"""
        log = DailyActivityLog(
            date=datetime.utcnow().strftime("%Y-%m-%d"),
            created_at=datetime.utcnow()
        )

        self.write_daily_activity(log)
        logger.info("New daily activity log created", date=log.date)

        return log

    def add_haiku_alert(self, alert_type: str, details: str, escalated: bool = False) -> bool:
        """
        Add Haiku alert to daily log.

        Args:
            alert_type: Type of alert
            details: Alert details
            escalated: Whether alert was escalated

        Returns:
            True if successful
        """
        log = self.read_daily_activity()

        alert = HaikuAlert(
            timestamp=datetime.utcnow(),
            alert_type=alert_type,
            details=details,
            escalated=escalated
        )

        log.haiku_alerts.append(alert)
        return self.write_daily_activity(log)

    def add_sonnet_adjustment(
        self,
        trigger: str,
        confidence_delta: float,
        rationale: str,
        news_influenced: bool = False
    ) -> bool:
        """
        Add Sonnet adjustment to daily log.

        Args:
            trigger: What triggered the adjustment
            confidence_delta: Change in confidence
            rationale: Explanation
            news_influenced: Whether news influenced the decision

        Returns:
            True if successful
        """
        log = self.read_daily_activity()

        adjustment = SonnetAdjustment(
            timestamp=datetime.utcnow(),
            trigger=trigger,
            confidence_delta=confidence_delta,
            rationale=rationale,
            news_influenced=news_influenced
        )

        log.sonnet_adjustments.append(adjustment)
        return self.write_daily_activity(log)

    # ========================================================================
    # ORACLE MEMORY MANAGEMENT
    # ========================================================================

    def read_oracle_memory(self) -> OracleMemory:
        """
        Read oracle memory.

        Returns:
            OracleMemory (creates new if doesn't exist)
        """
        data = self._atomic_read(self.oracle_path)

        if data is None:
            return self._create_new_oracle_memory()

        try:
            memory = OracleMemory(**data)
            return memory

        except Exception as e:
            logger.error("Failed to parse oracle memory", error=str(e))
            return self._create_new_oracle_memory()

    def write_oracle_memory(self, memory: OracleMemory) -> bool:
        """
        Write oracle memory atomically.

        Args:
            memory: OracleMemory to write

        Returns:
            True if successful
        """
        try:
            data = memory.model_dump(mode='json')
            self._atomic_write(self.oracle_path, data)

            logger.info(
                "Oracle memory updated",
                reflections_count=len(memory.reflections)
            )
            return True

        except Exception as e:
            logger.error("Failed to write oracle memory", error=str(e))
            return False

    def _create_new_oracle_memory(self) -> OracleMemory:
        """Create and write new oracle memory"""
        memory = OracleMemory(
            updated_at=datetime.utcnow()
        )

        self.write_oracle_memory(memory)
        logger.info("New oracle memory created")

        return memory

    def add_opus_reflection(self, reflection: OpusReflection) -> bool:
        """
        Add Opus reflection to oracle memory.

        Args:
            reflection: OpusReflection to add

        Returns:
            True if successful
        """
        memory = self.read_oracle_memory()
        memory.add_reflection(reflection)
        return self.write_oracle_memory(memory)

    # ========================================================================
    # UTILITY METHODS
    # ========================================================================

    def get_status(self) -> Dict[str, Any]:
        """
        Get comprehensive status of all context files.

        Returns:
            Status dictionary
        """
        status = {
            "regime": {
                "exists": self.regime_path.exists(),
                "path": str(self.regime_path)
            },
            "daily_activity": {
                "exists": self.activity_path.exists(),
                "path": str(self.activity_path)
            },
            "oracle_memory": {
                "exists": self.oracle_path.exists(),
                "path": str(self.oracle_path)
            }
        }

        # Add regime staleness if exists
        if status["regime"]["exists"]:
            staleness = self.check_staleness()
            status["regime"].update(staleness)

        # Add daily log date if exists
        if status["daily_activity"]["exists"]:
            log = self.read_daily_activity()
            status["daily_activity"]["date"] = log.date
            status["daily_activity"]["needs_rotation"] = log.should_rotate()

        # Add oracle memory stats if exists
        if status["oracle_memory"]["exists"]:
            memory = self.read_oracle_memory()
            status["oracle_memory"]["reflections_count"] = len(memory.reflections)
            if memory.reflections:
                accuracy = memory.get_recent_accuracy(days=3)
                status["oracle_memory"]["recent_accuracy"] = accuracy

        return status
