"""
Currency conversion utilities.

Thin wrapper around the ``currency_converter`` package that normalises
amounts to a base currency (USD by default) and fails safe to a 1:1 rate
when a quote is unavailable.
"""

import logging

from currency_converter import CurrencyConverter

logger = logging.getLogger('finmath.currency')

BASE_CURRENCY = 'USD'


class CurrencyHelper:
    converter = CurrencyConverter()

    @staticmethod
    def get_exchange_rate(from_currency, to_currency=BASE_CURRENCY):
        """Return the exchange rate from ``from_currency`` to ``to_currency``."""
        if from_currency == to_currency:
            return 1.0
        try:
            return CurrencyHelper.converter.convert(1, from_currency, to_currency)
        except Exception as e:
            logger.warning(
                f"Could not get exchange rate for {from_currency} to {to_currency}: {e}"
            )
            return 1.0

    @staticmethod
    def convert_amount(amount, from_currency, to_currency=BASE_CURRENCY):
        """Convert ``amount`` from ``from_currency`` into ``to_currency``."""
        rate = CurrencyHelper.get_exchange_rate(from_currency, to_currency)
        return amount * rate
