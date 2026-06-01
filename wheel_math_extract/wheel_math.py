"""
wheel_math.py
=============

Pure, dependency-free implementation of the math and core principles behind the
Wheel Strategy, extracted from the *AllYouNeedIsWheel* project.

No broker API, no database, no web framework — just the formulas. Every function
maps to a section in MATH_AND_PRINCIPLES.md.

The Wheel Strategy in one line:
    sell cash-secured puts -> (if assigned) own shares -> sell covered calls
    -> (if called away) -> sell puts again ... harvesting premium each cycle.
"""

from __future__ import annotations

import math
from datetime import datetime, timedelta, date

# One US equity option contract controls this many shares.
OPTION_MULTIPLIER = 100
WEEKS_PER_YEAR = 52

# Minimum premium floor used when no usable quote exists.
PREMIUM_FLOOR = 0.05


# --------------------------------------------------------------------------- #
# 2. Option premium (fair mid price)
# --------------------------------------------------------------------------- #
def calculate_premium(bid=0.0, ask=0.0, last=0.0):
    """Estimate an option's fair per-share premium.

    Prefers the bid/ask midpoint, then falls back to bid, ask, last trade,
    and finally a small floor so downstream math never collapses to zero.
    """
    bid = float(bid or 0)
    ask = float(ask or 0)
    last = float(last or 0)

    if bid > 0 and ask > 0:
        return (bid + ask) / 2  # midpoint — preferred fair value
    if bid > 0:
        return bid
    if ask > 0:
        return ask
    if last > 0:
        return last
    return PREMIUM_FLOOR


# --------------------------------------------------------------------------- #
# 3. Out-of-the-money percentage
# --------------------------------------------------------------------------- #
def otm_percentage(strike, current_price):
    """Signed distance of a strike from spot, as a percentage of spot.

    Positive => strike above spot (OTM for a call).
    Negative => strike below spot.
    """
    if not strike or not current_price:
        return 0.0
    return (strike - current_price) / current_price * 100


# --------------------------------------------------------------------------- #
# 4. Position sizing — recommended cash-secured put quantity
# --------------------------------------------------------------------------- #
def recommended_put_quantity(cash_balance, put_strike, num_tickers,
                             cash_factor=2.0, max_contracts=10):
    """Number of put contracts to sell, sized by cash and diversification.

    Allocates up to ``cash_factor`` x cash across ``num_tickers`` candidates,
    then divides by the per-contract cash requirement (strike x 100).
    Result is clamped to [1, max_contracts].
    """
    if not cash_balance or not put_strike:
        return 1
    num_tickers = num_tickers or 1

    max_allocation_per_stock = (cash_factor * cash_balance) / num_tickers
    potential = math.floor(max_allocation_per_stock /
                           (put_strike * OPTION_MULTIPLIER))
    return max(1, min(potential, max_contracts))


# --------------------------------------------------------------------------- #
# 5. Premium income & annualized return
# --------------------------------------------------------------------------- #
def premium_per_contract(premium_per_share):
    """Cash premium for one contract (100 shares)."""
    return premium_per_share * OPTION_MULTIPLIER


def covered_call_premium(call_ask, shares_owned):
    """Total premium from writing covered calls against owned shares.

    One contract per 100 shares owned.
    """
    contracts = math.floor(shares_owned / OPTION_MULTIPLIER)
    return premium_per_contract(call_ask) * contracts


def put_premium(put_ask, put_quantity):
    """Total premium collected from selling ``put_quantity`` cash-secured puts."""
    return premium_per_contract(put_ask) * put_quantity


def put_exercise_cost(put_strike, put_quantity):
    """Capital at risk (notional) if every put is assigned."""
    return put_strike * put_quantity * OPTION_MULTIPLIER


def weekly_return_pct(total_weekly_premium, total_portfolio_value):
    """Weekly premium as a percentage of total portfolio value."""
    if total_portfolio_value <= 0:
        return 0.0
    return total_weekly_premium / total_portfolio_value * 100


def projected_annual_income(total_weekly_premium):
    """Annualize weekly premium (x52 weeks)."""
    return total_weekly_premium * WEEKS_PER_YEAR


def projected_annual_return_pct(total_weekly_premium, total_portfolio_value):
    """Projected annual premium yield against the portfolio, in percent."""
    if total_portfolio_value <= 0:
        return 0.0
    return projected_annual_income(total_weekly_premium) / total_portfolio_value * 100


# --------------------------------------------------------------------------- #
# 6. Rollover — approaching-strike detection
# --------------------------------------------------------------------------- #
def strike_distance_pct(stock_price, strike, option_type):
    """Signed distance from spot to strike as a percent of strike.

    For a short PUT we worry as price falls toward strike, for a short CALL as
    price rises toward strike. Negative result => option has crossed in-the-money.
    """
    option_type = (option_type or "").upper()
    if option_type in ("PUT", "P"):
        difference = strike - stock_price
    else:  # CALL
        difference = stock_price - strike
    if not strike:
        return 0.0
    return difference / strike * 100


def is_approaching_strike(stock_price, strike, option_type, threshold=10.0):
    """True when a short option is within ``threshold`` percent of its strike
    (and not yet crossed). These are roll candidates."""
    pct = strike_distance_pct(stock_price, strike, option_type)
    return 0 <= pct < threshold


# --------------------------------------------------------------------------- #
# 7. Expiration date math
# --------------------------------------------------------------------------- #
def closest_friday(today=None):
    """Date of the nearest upcoming Friday (today if today is Friday)."""
    today = today or datetime.now().date()
    weekday = today.weekday()  # Mon=0 ... Sun=6
    if weekday < 4:
        days_to_add = 4 - weekday
    elif weekday == 4:
        days_to_add = 0
    else:
        days_to_add = 4 + (7 - weekday)
    return today + timedelta(days=days_to_add)


def next_monthly_expiration(today=None):
    """Next monthly options expiration (3rd Friday), as a date."""
    today = today or datetime.now().date()
    year, month = today.year, today.month

    def third_friday(y, m):
        first = date(y, m, 1)
        wd = first.weekday()
        days_to_add = (4 - wd) if wd < 4 else (4 + (7 - wd))
        first_friday = first + timedelta(days=days_to_add)
        return first_friday + timedelta(days=14)

    tf = third_friday(year, month)
    if tf < today:
        if month == 12:
            year, month = year + 1, 1
        else:
            month += 1
        tf = third_friday(year, month)
    return tf


# --------------------------------------------------------------------------- #
# 8. Strike ladder around a price
# --------------------------------------------------------------------------- #
def strikes_around_price(price, interval, num_strikes):
    """Evenly spaced strikes bracketing ``price``, snapped to ``interval``.

    Returns roughly half below and half above the current price.
    """
    nearest_below = math.floor(price / interval) * interval
    strikes = []
    for i in range(num_strikes // 2, 0, -1):
        strikes.append(nearest_below - i * interval)
    strikes.append(nearest_below)
    for i in range(1, num_strikes // 2 + 1):
        strikes.append(nearest_below + i * interval)
    return strikes


# --------------------------------------------------------------------------- #
# 9. Volatility enrichment — at-the-money implied volatility
# --------------------------------------------------------------------------- #
def atm_implied_volatility(calls, current_price):
    """Pick the implied volatility of the at-the-money call.

    ``calls`` is an iterable of dicts with 'strike' and 'impliedVolatility'.
    Selects the strike closest to spot. Higher IV => richer premiums (more risk).
    """
    calls = list(calls)
    if not calls or not current_price:
        return None
    atm = min(calls, key=lambda c: abs(c["strike"] - current_price))
    return atm.get("impliedVolatility")


# --------------------------------------------------------------------------- #
# 10. Currency normalization
# --------------------------------------------------------------------------- #
def convert_amount(amount, exchange_rate):
    """Normalize an amount to the base currency given an exchange rate
    (rate is 1.0 when already in the base currency)."""
    return amount * exchange_rate


# --------------------------------------------------------------------------- #
# Demo
# --------------------------------------------------------------------------- #
if __name__ == "__main__":
    spot, strike, ask = 100.0, 95.0, 1.20
    print("Wheel Strategy math demo")
    print("-" * 40)
    print(f"Premium (mid of 1.10/1.30): {calculate_premium(1.10, 1.30):.2f}")
    print(f"OTM % of {strike} put vs {spot}: {otm_percentage(strike, spot):.2f}%")
    qty = recommended_put_quantity(cash_balance=50_000, put_strike=strike,
                                   num_tickers=5)
    print(f"Recommended put contracts: {qty}")
    wk = put_premium(ask, qty)
    print(f"Weekly put premium: ${wk:.2f}")
    print(f"Capital secured if assigned: ${put_exercise_cost(strike, qty):,.0f}")
    print(f"Projected annual income: ${projected_annual_income(wk):,.2f}")
    print(f"Annual return on $200k: "
          f"{projected_annual_return_pct(wk, 200_000):.2f}%")
    print(f"Approaching strike? {is_approaching_strike(96, strike, 'PUT')}")
    print(f"Closest Friday: {closest_friday()}")
    print(f"Next monthly expiry: {next_monthly_expiration()}")
