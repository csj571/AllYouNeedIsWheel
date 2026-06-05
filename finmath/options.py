"""
Options strike math for the wheel strategy.

Broker-agnostic helpers for picking out-of-the-money strikes and snapping
prices to conventional option strike increments.

Note: the original ``api/services/options_service.py`` depended on a live
Interactive Brokers connection and was stubbed out during the SnapTrade
migration (every method returned an error or ``pass``). This module provides
clean, dependency-free implementations of the math those methods described,
so the calculations are reusable without any market-data connection.
"""

import math

from .dates import get_strikes_around_price  # re-exported for convenience

__all__ = [
    "adjust_to_standard_strike",
    "otm_strike",
    "otm_percentage",
    "get_strikes_around_price",
]


def adjust_to_standard_strike(price):
    """
    Snap a price to a conventional option strike increment.

    Uses a common heuristic for US equity options:

    * price < $25   -> $0.50 increments
    * $25 - $200    -> $1.00 increments
    * price > $200  -> $5.00 increments

    Args:
        price (float): Raw target price.

    Returns:
        float: Nearest standard strike.
    """
    if price < 25:
        interval = 0.5
    elif price <= 200:
        interval = 1.0
    else:
        interval = 5.0

    return round(round(price / interval) * interval, 2)


def otm_strike(price, otm_pct, option_type, snap=True):
    """
    Compute the strike that is ``otm_pct`` percent out-of-the-money.

    For a CALL, the OTM strike is above the current price; for a PUT it is
    below. This is the core strike-selection math for cash-secured puts and
    covered calls in the wheel strategy.

    Args:
        price (float): Current underlying price.
        otm_pct (float): Desired percentage out of the money (e.g. 10 for 10%).
        option_type (str): ``"CALL"`` or ``"PUT"`` (case-insensitive).
        snap (bool): If True, snap the result to a standard strike increment.

    Returns:
        float: The target strike price.
    """
    option_type = option_type.upper()
    if option_type == "CALL":
        target = price * (1 + otm_pct / 100.0)
    elif option_type == "PUT":
        target = price * (1 - otm_pct / 100.0)
    else:
        raise ValueError(f"option_type must be 'CALL' or 'PUT', got {option_type!r}")

    return adjust_to_standard_strike(target) if snap else target


def otm_percentage(price, strike, option_type):
    """
    Compute how far out-of-the-money a strike is, as a percentage.

    The inverse of :func:`otm_strike`. Returns a positive percentage when the
    strike is out of the money and a negative one when it is in the money.

    Args:
        price (float): Current underlying price.
        strike (float): Option strike price.
        option_type (str): ``"CALL"`` or ``"PUT"`` (case-insensitive).

    Returns:
        float: Distance out of the money, in percent.
    """
    if price <= 0:
        return 0.0

    option_type = option_type.upper()
    if option_type == "CALL":
        return (strike - price) / price * 100.0
    elif option_type == "PUT":
        return (price - strike) / price * 100.0
    raise ValueError(f"option_type must be 'CALL' or 'PUT', got {option_type!r}")
