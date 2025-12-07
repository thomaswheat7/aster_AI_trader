"""
Exchange Factory

Creates exchange adapter instances based on configuration.
Supports switching between exchanges via settings.
"""

from typing import Optional
import structlog

from src.data.exchange_adapter import ExchangeAdapter
from src.data.aster_adapter import AsterAdapter
from src.data.hyperliquid_adapter import HyperliquidAdapter
from config.settings import settings

logger = structlog.get_logger()


class ExchangeFactory:
    """
    Factory for creating exchange adapters.

    Supports multiple exchanges with easy switching via configuration.
    """

    @staticmethod
    def create_exchange(
        exchange_name: Optional[str] = None,
        **kwargs
    ) -> ExchangeAdapter:
        """
        Create an exchange adapter based on configuration.

        Args:
            exchange_name: Name of exchange ("aster" or "hyperliquid")
                          If None, uses settings.EXCHANGE_NAME
            **kwargs: Additional arguments passed to adapter constructor

        Returns:
            ExchangeAdapter instance

        Raises:
            ValueError: If exchange_name is unknown

        Examples:
            # Use default exchange from settings
            exchange = ExchangeFactory.create_exchange()

            # Explicitly create Hyperliquid adapter
            exchange = ExchangeFactory.create_exchange("hyperliquid")

            # Create with custom parameters
            exchange = ExchangeFactory.create_exchange(
                "hyperliquid",
                testnet=False
            )
        """
        if exchange_name is None:
            exchange_name = getattr(settings, 'EXCHANGE_NAME', 'hyperliquid')

        exchange_name = exchange_name.lower()

        logger.info(
            "Creating exchange adapter",
            exchange=exchange_name,
            kwargs=list(kwargs.keys())
        )

        if exchange_name == "aster":
            return AsterAdapter(
                api_key=kwargs.get('api_key', settings.ASTER_API_KEY),
                api_secret=kwargs.get('api_secret', settings.ASTER_API_SECRET)
            )

        elif exchange_name == "hyperliquid":
            return HyperliquidAdapter(
                private_key=kwargs.get('private_key', getattr(settings, 'HYPERLIQUID_PRIVATE_KEY', '')),
                testnet=kwargs.get('testnet', getattr(settings, 'HYPERLIQUID_TESTNET', True))
            )

        else:
            raise ValueError(
                f"Unknown exchange: {exchange_name}. "
                f"Supported: 'aster', 'hyperliquid'"
            )

    @staticmethod
    def get_supported_exchanges() -> list:
        """
        Get list of supported exchanges.

        Returns:
            List of exchange names
        """
        return ["aster", "hyperliquid"]

    @staticmethod
    def get_current_exchange_name() -> str:
        """
        Get the currently configured exchange name.

        Returns:
            Exchange name from settings
        """
        return getattr(settings, 'EXCHANGE_NAME', 'hyperliquid').lower()
