# finmath

Broker-agnostic **financial math for the wheel options strategy**.

This is the calculation core extracted from
[AllYouNeedIsWheel](https://github.com/csj571/AllYouNeedIsWheel) and packaged
as a standalone, dependency-light Python library. There is **no broker, web
framework, or database** here — just the math, operating on plain Python
values and dictionaries so it is easy to import, test, and reuse.

## Modules

| Module | What it does |
| --- | --- |
| `finmath.dates` | Expiration-date math (closest Friday, monthly expiration), strike grids, market-hours check, currency/percentage formatting |
| `finmath.options` | Out-of-the-money strike selection and standard-strike rounding for cash-secured puts and covered calls |
| `finmath.currency` | Currency conversion to a base currency (USD by default) with safe fallback |
| `finmath.portfolio` | Position market value, balance summary, and weekly short-option income |
| `finmath.weeklys` | Downloads the CBOE weekly-options universe and enriches it with price, sector, beta, earnings date, and ATM implied volatility (via yfinance) |

## Install

```bash
pip install -r requirements.txt
# or, as a package:
pip install .            # core modules only
pip install '.[weeklys]' # also installs requests / yfinance / pandas
```

Core math (`dates`, `options`, `currency`, `portfolio`) needs only `pytz` and
`currencyconverter`. The `weeklys` module additionally needs `requests`,
`yfinance`, and `pandas`, so it is **not** imported by `finmath/__init__.py` —
import it explicitly when you need it.

## Usage

```python
from finmath import (
    get_closest_friday,
    get_next_monthly_expiration,
    otm_strike,
    otm_percentage,
    compute_weekly_option_income,
    CurrencyHelper,
)

# Expiration math
get_closest_friday()            # -> datetime.date of the coming Friday
get_next_monthly_expiration()   # -> "YYYYMMDD" of the 3rd Friday

# Wheel-strategy strike selection
otm_strike(420.0, 10, "CALL")   # strike ~10% above price, snapped to a standard increment
otm_strike(420.0, 10, "PUT")    # strike ~10% below price
otm_percentage(420.0, 380.0, "PUT")  # how far OTM a given put strike is, in %

# Currency conversion
CurrencyHelper.convert_amount(100, "EUR", "USD")

# Weekly income from short options expiring this week
positions = [
    {"symbol": "AAPL", "position": -2, "avg_cost": 1.35,
     "strike": 180.0, "expiration": "20260612", "option_type": "PUT"},
]
compute_weekly_option_income(positions)
# -> {"total_income": 2.70, "total_put_notional": 36000.0, ...}
```

### CBOE weeklys report

```bash
python -m finmath.weeklys
```

Downloads the current CBOE weeklys list and writes an enriched CSV
(`enriched_weeklys_<date>.csv`) into a local `weeklys_archive/` directory.

## Notes

- `finmath.options` is a clean reimplementation of the strike math described
  by the original `options_service.py`, which had been stubbed out during the
  project's Interactive Brokers → SnapTrade migration. It does not fetch live
  market data; pair it with a market-data provider for live chains.
- `adjust_to_standard_strike` uses a common heuristic for US equity strike
  increments ($0.50 under $25, $1 up to $200, $5 above). Adjust to match your
  instrument's listed strikes if needed.

## License

Apache License 2.0 — see [LICENSE](LICENSE).
