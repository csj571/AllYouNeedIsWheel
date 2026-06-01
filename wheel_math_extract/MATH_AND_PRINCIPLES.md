# The Wheel Strategy — Math & Core Principles

This document distills the **mathematical formulas** and **core strategic
principles** that drive *AllYouNeedIsWheel*, independent of any broker API
(SnapTrade / Interactive Brokers), database, or web framework. Everything below
is reconstructed from the project's source and reorganized into pure,
portable logic. The accompanying `wheel_math.py` implements every formula here
with no third-party dependencies.

---

## 1. What the Wheel Strategy Is

The **Wheel** is a systematic, income-oriented options strategy that cycles
between two phases on stocks you are willing to own:

1. **Cash-Secured Put (CSP) phase** — You sell put options against cash you set
   aside. You collect premium up front.
   - If the put expires **out-of-the-money (OTM)**, you keep the premium and
     repeat.
   - If the put is **assigned**, you buy 100 shares per contract at the strike
     price (effectively at a discount, since the premium lowers your cost
     basis).

2. **Covered Call (CC) phase** — Once you own shares, you sell call options
   against them, collecting more premium.
   - If the call expires OTM, you keep the premium and the shares, then repeat.
   - If the call is assigned, your shares are sold (called away) at the strike,
     and you return to the CSP phase.

The "wheel" is the repeating loop: **sell puts → get assigned → sell calls →
get called away → sell puts …**, harvesting premium at every step.

### Key principles encoded in this codebase

- **Only sell options on stocks you'd be happy to own.** Custom tickers are
  watched specifically for put-selling candidates.
- **Sell OTM options** to bias toward keeping premium without assignment. The
  app computes how far OTM each strike is.
- **Size positions by available cash and diversification**, never by gut feel.
- **Premium is recurring income.** Weekly premium is annualized (×52) to judge
  the yield of the strategy against the portfolio.
- **Roll positions** that are approaching the strike (within ~10%) to avoid
  assignment while continuing to collect credit.

---

## 2. Option Premium (Fair Mid Price)

When quoting the premium for an option, use the **bid/ask midpoint** when both
sides are available, then degrade gracefully.

```
if bid > 0 and ask > 0:   premium = (bid + ask) / 2     # midpoint (preferred)
elif bid > 0:             premium = bid
elif ask > 0:             premium = ask
elif last > 0:            premium = last                 # last-trade fallback
else:                     premium = 0.05                 # floor
```

The midpoint is the standard estimate of an option's fair value between the
spread. The `0.05` floor prevents a zero/blank quote from collapsing downstream
calculations.

> Source: `frontend/static/js/dashboard/options-table.js → calculatePremium`

---

## 3. Out-of-the-Money (OTM) Percentage

How far a strike sits from the current stock price, as a signed percentage:

```
OTM% = (strike − current_price) / current_price × 100
```

- For a **call**, a positive value means the strike is above spot (OTM call).
- For a **put**, you typically look at the magnitude below spot.

This is the primary "safety" knob: a larger OTM% means a lower probability of
assignment (and a smaller premium).

> Source: `options-table.js → calculateOTMPercentage`

---

## 4. Position Sizing — Recommended Put Quantity

Contracts are sized from **available cash**, spread across the number of
candidate tickers for **diversification**:

```
max_allocation_per_stock = (2.0 × cash_balance) / number_of_tickers
potential_contracts       = floor( max_allocation_per_stock / (put_strike × 100) )
recommended_quantity      = clamp( potential_contracts, min = 1, max = 10 )
```

- The `× 100` is the **options multiplier** — one contract controls 100 shares,
  so the cash required to secure one put is `strike × 100`.
- The `2.0 ×` factor allows up to **200% of cash** notional exposure (margin /
  reuse of cash across non-overlapping assignments).
- The result is clamped to **[1, 10]** contracts to keep any single position
  reasonable.

> Source: `options-table.js → calculateRecommendedPutQuantity`

---

## 5. Premium Income & Annualized Return

### Per-contract premium
One contract = 100 shares, so the cash premium per contract is:

```
premium_per_contract = option_premium_per_share × 100
```

### Weekly premium across the book

```
call_premium  = call_ask × 100 × floor(shares_owned / 100)   # covered calls
put_premium   = put_ask  × 100 × put_quantity                # cash-secured puts
total_weekly_premium = total_call_premium + total_put_premium
```

Covered calls are only written when you own at least 100 shares
(`floor(shares_owned / 100)` contracts). Puts can be written on watched
("custom") tickers regardless of current holdings.

### Put assignment / exercise cost (capital at risk)

```
put_exercise_cost = put_strike × put_quantity × 100
```

This is the cash you must have secured if every put is assigned — also called
the **PUT notional value**.

### Returns

```
weekly_return%          = total_weekly_premium / total_portfolio_value × 100
projected_annual_income = total_weekly_premium × 52
projected_annual_return% = projected_annual_income / total_portfolio_value × 100
```

The **×52** annualizes the weekly premium (52 weeks/year), the headline metric
for judging the wheel's yield.

> Source: `options-table.js → calculateEarningsSummary`,
> `api/services/portfolio_service.py → get_weekly_option_income`

---

## 6. Rollover Math (Approaching-Strike Detection)

When an open short option drifts toward its strike, the app flags it for
rolling. The distance from strike, as a percentage:

```
# For a short PUT (worry when price falls toward strike):
difference  = strike − stock_price
percent_diff = difference / strike × 100

# For a short CALL (worry when price rises toward strike):
difference  = stock_price − strike
percent_diff = difference / strike × 100
```

- `0 ≤ percent_diff < 10%` → **approaching the strike** (flagged).
- `percent_diff < 5%` → high-alert (styled most urgently).
- `percent_diff < 0` → the option has **crossed** the strike (in-the-money);
  these sort first.

A **rollover** is mechanically two orders:
1. **Buy to close** the current (near-the-money) contract.
2. **Sell to open** a new contract at a further strike and/or later expiration,
   ideally for a **net credit**.

> Source: `frontend/static/js/rollover/rollover.js`,
> `api/routes/options.py → rollover_option`

---

## 7. Expiration Date Math

The wheel is run on weeklies and monthlies, so the app computes standard
expiration dates.

### Closest Friday
Most weekly options expire Friday. From today's weekday (Mon=0 … Sun=6):

```
if weekday < 4:    days_to_add = 4 − weekday        # Mon–Thu → this Friday
elif weekday == 4: days_to_add = 0                  # already Friday
else:              days_to_add = 4 + (7 − weekday)  # weekend → next Friday
closest_friday = today + days_to_add
```

### Monthly expiration (3rd Friday)

```
first_friday = first day of month advanced to its first Friday
third_friday = first_friday + 14 days
if third_friday is in the past → roll to next month and recompute
```

> Source: `core/utils.py → get_closest_friday`, `get_next_monthly_expiration`

---

## 8. Strike Ladder Around a Price

To build an option chain view, generate evenly spaced strikes bracketing spot:

```
nearest_strike_below = floor(price / interval) × interval
strikes = [ nearest_strike_below − i×interval  for i in (n/2 … 1) ]
        + [ nearest_strike_below ]
        + [ nearest_strike_below + i×interval  for i in (1 … n/2) ]
```

This yields `num_strikes` strikes, roughly half below and half above the
current price, snapped to the strike `interval`.

> Source: `core/utils.py → get_strikes_around_price`

---

## 9. Volatility Enrichment (ATM Implied Volatility)

For ranking candidates, the app reads the **at-the-money implied volatility**
from the nearest expiration's call chain — the strike whose distance to spot is
smallest:

```
atm_index = argmin( | call.strike − current_price | )
atm_iv    = calls[atm_index].impliedVolatility
```

Higher IV → richer premiums (but more risk). Beta is also captured as a coarse
volatility proxy when live IV is unavailable.

> Source: `enriched_weeklies.py → get_iv_and_earnings`

---

## 10. Currency Normalization

All amounts are normalized to a base currency (USD) before aggregation:

```
converted_amount = amount × exchange_rate(from_currency → USD)
exchange_rate(X → X) = 1.0
```

> Source: `core/currency.py → CurrencyHelper`

---

## Glossary

| Term | Meaning |
|------|---------|
| **CSP** | Cash-Secured Put — sell a put with cash reserved to buy the shares if assigned |
| **CC** | Covered Call — sell a call against shares you own |
| **OTM** | Out-of-the-money — strike on the "safe" side of spot |
| **Premium** | Cash received for selling the option |
| **Multiplier (×100)** | One US equity option contract controls 100 shares |
| **Notional** | `strike × 100 × contracts` — full cash value if assigned |
| **Roll** | Close a near-the-money short option and reopen further out for net credit |
| **Annualization** | `weekly × 52` to express yield on a yearly basis |

---

*Extracted from the AllYouNeedIsWheel codebase. The formulas above are the
broker-agnostic core; the original project wires them to live market data,
SnapTrade portfolio data, and a Flask + JavaScript UI.*
