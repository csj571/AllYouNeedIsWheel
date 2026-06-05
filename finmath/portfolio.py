"""
Portfolio math for the wheel strategy.

Broker-agnostic calculations extracted from the original
``api/services/portfolio_service.py``. The original class was wired directly
to a live SnapTrade connection; here the math operates on plain position and
balance dictionaries so it can be unit-tested and reused with data from any
source.

Expected position dict shape (only the keys used by the math)::

    {
        "symbol": "AAPL",
        "position": -2,            # signed contract / share count
        "avg_cost": 1.35,          # premium per contract or cost basis
        "strike": 180.0,           # options only
        "expiration": "20260612",  # YYYYMMDD, options only
        "option_type": "PUT",      # "CALL" / "PUT", options only
    }
"""

from datetime import datetime, timedelta

__all__ = [
    "position_market_value",
    "summarize_balances",
    "compute_weekly_option_income",
]


def position_market_value(units, price):
    """Market value of a position: ``units * price``."""
    return (units or 0) * (price or 0)


def summarize_balances(balances, currency="USD"):
    """
    Aggregate a list of balance dicts into cash and account value.

    Mirrors the original SnapTrade balance translation: a ``cash`` entry and
    a ``total`` entry, both in the requested currency. Falls back to using the
    cash balance as the account value when no total is reported.

    Args:
        balances (list): List of balance dicts with ``type``, ``value`` and a
            nested ``currency.code``.
        currency (str): Currency code to filter on.

    Returns:
        dict: ``{"cash_balance", "account_value"}``.
    """
    cash_balance = 0
    account_value = 0

    if isinstance(balances, list):
        for balance in balances:
            if not balance:
                continue
            code = balance.get('currency', {}).get('code')
            if code != currency:
                continue
            if balance.get('type') == 'cash':
                cash_balance = balance.get('value', 0)
            elif balance.get('type') == 'total':
                account_value = balance.get('value', 0)

    if account_value == 0 and cash_balance > 0:
        account_value = cash_balance

    return {"cash_balance": cash_balance, "account_value": account_value}


def compute_weekly_option_income(positions, reference_date=None):
    """
    Compute expected income from short option positions expiring this week.

    Considers only short positions (``position < 0``) whose expiration falls
    on or before the coming Friday. Income is ``premium_per_contract *
    contracts``; for short puts the cash-secured notional is also reported.

    Args:
        positions (list): List of option position dicts (see module docstring).
        reference_date (datetime, optional): "Today" for testing. Defaults to
            ``datetime.now()``.

    Returns:
        dict: Per-position breakdown plus totals, matching the original
            service's output shape.
    """
    today = reference_date or datetime.now()
    days_until_friday = (4 - today.weekday()) % 7
    this_friday = today + timedelta(days=days_until_friday)
    this_friday_str = this_friday.strftime('%Y%m%d')

    weekly_positions = []
    total_income = 0

    for pos in positions:
        # Only short positions generate premium income
        if pos.get('position', 0) >= 0:
            continue

        expiration = pos.get('expiration')
        if not expiration or expiration > this_friday_str:
            continue

        contracts = abs(pos.get('position', 0))
        premium_per_contract = pos.get('avg_cost', 0)
        income = premium_per_contract * contracts
        total_income += income

        notional_value = None
        if pos.get('option_type') == 'PUT':
            strike = pos.get('strike', 0)
            notional_value = strike * 100 * contracts

        weekly_positions.append({
            'symbol': pos.get('symbol', ''),
            'option_type': pos.get('option_type', ''),
            'strike': pos.get('strike', 0),
            'expiration': expiration,
            'position': pos.get('position', 0),
            'premium_per_contract': premium_per_contract,
            'avg_cost': premium_per_contract,
            'income': income,
            'commission': 0,
            'notional_value': notional_value,
        })

    return {
        'positions': weekly_positions,
        'total_income': total_income,
        'total_commission': 0,
        'positions_count': len(weekly_positions),
        'this_friday': this_friday.strftime('%Y-%m-%d'),
        'total_put_notional': sum(
            p.get('notional_value', 0)
            for p in weekly_positions
            if p.get('option_type') == 'PUT'
        ),
    }
