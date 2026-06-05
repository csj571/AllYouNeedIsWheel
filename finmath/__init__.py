"""
finmath -- financial math for the wheel options strategy.

A standalone, broker-agnostic library of the financial calculations used by
AllYouNeedIsWheel: expiration-date and strike math, out-of-the-money strike
selection, currency conversion, weekly option-income computation, and CBOE
weekly-options universe enrichment.

Quick start::

    from finmath import otm_strike, get_closest_friday, compute_weekly_option_income

    get_closest_friday()                      # -> datetime.date
    otm_strike(420.0, 10, "CALL")             # -> standard strike ~10% OTM
"""

from .dates import (
    get_closest_friday,
    get_next_monthly_expiration,
    parse_date_string,
    format_date_string,
    format_currency,
    format_percentage,
    get_strikes_around_price,
    is_market_hours,
)
from .options import (
    adjust_to_standard_strike,
    otm_strike,
    otm_percentage,
)
from .currency import CurrencyHelper, BASE_CURRENCY
from .portfolio import (
    position_market_value,
    summarize_balances,
    compute_weekly_option_income,
)

__version__ = "0.1.0"

__all__ = [
    # dates / strikes
    "get_closest_friday",
    "get_next_monthly_expiration",
    "parse_date_string",
    "format_date_string",
    "format_currency",
    "format_percentage",
    "get_strikes_around_price",
    "is_market_hours",
    # options
    "adjust_to_standard_strike",
    "otm_strike",
    "otm_percentage",
    # currency
    "CurrencyHelper",
    "BASE_CURRENCY",
    # portfolio
    "position_market_value",
    "summarize_balances",
    "compute_weekly_option_income",
]
