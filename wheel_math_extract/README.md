# Wheel Strategy — Math & Core Principles (Extract)

A self-contained, broker-agnostic extraction of the **mathematical formulas**
and **strategic principles** from the *AllYouNeedIsWheel* project. No SnapTrade,
no Interactive Brokers, no database, no Flask — just the core logic.

## Contents

| File | What it is |
|------|------------|
| `MATH_AND_PRINCIPLES.md` | Plain-language explanation of the Wheel Strategy and every formula, with source references. |
| `wheel_math.py` | Pure-Python (stdlib-only) implementation of all the formulas. Run it directly for a worked demo. |

## Quick start

```bash
python3 wheel_math.py
```

No dependencies required (Python 3.x standard library only).

## The Wheel in one sentence

> Sell cash-secured puts on stocks you'd be happy to own; if assigned, sell
> covered calls on the shares; if called away, sell puts again — collecting
> option premium at every step.

See `MATH_AND_PRINCIPLES.md` for the full breakdown:
premium pricing, OTM%, position sizing, premium income & annualized return,
rollover detection, expiration-date math, strike ladders, ATM implied
volatility, and currency normalization.
