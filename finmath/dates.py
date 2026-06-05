"""
Date, expiration, and strike math for options trading.

Pure functions with no broker or web-framework dependencies. Extracted from
the original ``core/utils.py`` (the infrastructure helpers for log/report
rotation were intentionally left behind -- this module is math only).
"""

import math
from datetime import datetime, timedelta, time as datetime_time

import pytz


def get_closest_friday():
    """
    Get the closest upcoming Friday from today.

    Returns:
        datetime.date: Date of the closest Friday (today if today is Friday).
    """
    today = datetime.now().date()

    # Day of the week (0 is Monday, 4 is Friday)
    weekday = today.weekday()

    if weekday < 4:        # Monday to Thursday
        days_to_add = 4 - weekday
    elif weekday == 4:     # Friday
        days_to_add = 0
    else:                  # Weekend -> next Friday
        days_to_add = 4 + (7 - weekday)

    return today + timedelta(days=days_to_add)


def get_next_monthly_expiration():
    """
    Get the next monthly options expiration date (3rd Friday of the month).

    Returns:
        str: Next monthly expiration date in YYYYMMDD format.
    """
    today = datetime.now().date()

    year = today.year
    month = today.month

    first_day = datetime(year, month, 1).date()

    # First Friday of the month
    weekday = first_day.weekday()
    if weekday < 4:        # Monday to Thursday
        days_to_add = 4 - weekday
    else:                  # Friday to Sunday
        days_to_add = 4 + (7 - weekday)

    first_friday = first_day + timedelta(days=days_to_add)

    # The third Friday is 14 days after the first Friday
    third_friday = first_friday + timedelta(days=14)

    # If the third Friday is in the past, move to next month
    if third_friday < today:
        if month == 12:
            year += 1
            month = 1
        else:
            month += 1

        first_day = datetime(year, month, 1).date()

        weekday = first_day.weekday()
        if weekday < 4:
            days_to_add = 4 - weekday
        else:
            days_to_add = 4 + (7 - weekday)

        first_friday = first_day + timedelta(days=days_to_add)
        third_friday = first_friday + timedelta(days=14)

    return third_friday.strftime('%Y%m%d')


def parse_date_string(date_str):
    """
    Parse a date string in YYYYMMDD format.

    Args:
        date_str (str): Date string in YYYYMMDD format.

    Returns:
        datetime: Parsed datetime object.
    """
    return datetime.strptime(date_str, "%Y%m%d")


def format_date_string(date_obj):
    """
    Format a datetime object as YYYYMMDD.

    Args:
        date_obj (datetime): Datetime object.

    Returns:
        str: Date string in YYYYMMDD format.
    """
    return date_obj.strftime("%Y%m%d")


def format_currency(value):
    """Format a value as currency, treating None/NaN as $0.00."""
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return "$0.00"
    return f"${value:.2f}"


def format_percentage(value):
    """Format a value as a percentage, treating None/NaN as 0.00%."""
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return "0.00%"
    return f"{value:.2f}%"


def get_strikes_around_price(price, interval, num_strikes):
    """
    Generate a list of strikes around a given price at a fixed interval.

    Args:
        price (float): The current underlying price.
        interval (float): Strike price interval.
        num_strikes (int): Total number of strikes to generate
            (roughly half above, half below).

    Returns:
        list: Sorted list of strike prices.
    """
    strikes = []

    # Nearest strike at or below the current price
    nearest_strike_below = math.floor(price / interval) * interval

    # Strikes below the price
    for i in range(num_strikes // 2, 0, -1):
        strikes.append(nearest_strike_below - (i * interval))

    # The nearest strike below
    strikes.append(nearest_strike_below)

    # Strikes above the price
    for i in range(1, num_strikes // 2 + 1):
        strikes.append(nearest_strike_below + (i * interval))

    return strikes


def is_market_hours(include_after_hours=False):
    """
    Check whether the current time is within US equity market hours.

    Standard market hours are 9:30 AM to 4:00 PM ET, Monday to Friday.
    After-hours trading is 4:00 PM to 8:00 PM ET; pre-market is
    4:00 AM to 9:30 AM ET.

    Args:
        include_after_hours (bool): Whether to count pre-market and
            after-hours as market hours.

    Returns:
        bool: True if it is currently market hours, False otherwise.
    """
    eastern = pytz.timezone('US/Eastern')
    now = datetime.now(eastern)

    # Weekend
    if now.weekday() >= 5:  # 5 is Saturday, 6 is Sunday
        return False

    current_time = now.time()

    market_open = datetime_time(9, 30)
    market_close = datetime_time(16, 0)

    # Regular market hours
    if market_open <= current_time <= market_close:
        return True

    if not include_after_hours:
        return False

    # Extended hours
    pre_market_open = datetime_time(4, 0)
    after_hours_close = datetime_time(20, 0)

    # Pre-market (4:00 AM - 9:30 AM ET)
    if pre_market_open <= current_time < market_open:
        return True

    # After-hours (4:00 PM - 8:00 PM ET)
    if market_close < current_time <= after_hours_close:
        return True

    return False
