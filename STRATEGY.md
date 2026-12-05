# STRATEGY.md — Patient Long

## How the bot decides

The bot trades ETH, SOL and RAY against BTC on 15-minute candles, starting
from 1 BTC of paper money. It is long-only, diversified, and trades rarely.

1. **Warm-up (24 steps / 6 hours).** The bot answers `hold` for the first
   24 steps while it builds a close history per asset. No position is opened
   on the first noisy hours of a window.
2. **Entry (per asset).** Once warmed up, the bot buys an asset with 33% of
   total holdings when that asset's 12-candle return (close now vs close 12
   candles ago) is above 0% — i.e. the medium-term trend is not down. Each
   asset is judged on its own: in a window where one asset is falling, the
   bot simply does not buy it. No new buys after step 280 (an order decided
   on the last step never fills).
3. **Exit (per asset).** The only exit is a trailing stop: when the close
   falls 5% below the highest close since the position opened, the bot sells
   100% of the position. 5% is about 16x the 15-minute noise (sd 0.31–0.46%
   per candle), so the stop survives ordinary chop and fires only on a real
   breakdown.
4. **Re-entry.** After a stop-out the bot waits 48 steps (12 hours) and
   only re-enters that asset when its 12-candle return is above +1% — strong
   evidence of a recovery, not a bounce. It never chases the same asset
   straight back in.

## Why this shape

The score is final BTC × (1 − worst drawdown), so a deep drawdown costs as
much as a lost gain, and every trade pays 0.3% plus a one-candle fill lag.

- **Fast signals lose.** The momentum baseline (buy 20% on an up candle,
  sell 100% on a down candle) flips 440 times on the practice window, pays
  the fee 440 times and finishes at 0.79 BTC with a 21% drawdown (score
  0.62). The 15-minute noise is the same size as the fee, so any
  one-candle signal drowns in whipsaw. This bot makes 3 trades on the
  practice window.
- **The practice window rewards being long.** BTC fell 11.3% in USD over
  2026-12-01–04 while ETH/SOL/RAY fell only 2.5–5.0%, so the three assets
  gained 7–10% against BTC. Buy-and-hold of all three at 33% scores 1.054.
  This bot keeps that upside (score 1.064 on the practice window) while
  adding a stop that caps the downside: on the inverted (bear-regime)
  window it scores 0.914 where buy-and-hold scores 0.823, and on the
  time-reversed window 0.947 vs 0.823.
- **Diversification, not concentration.** 33% in each asset (99% invested)
  means no single-asset bet; the best single asset (ETH) scores 1.069 on
  the practice window, but picking it in advance is impossible.

## Parameters

| Parameter | Value | Reason |
|---|---|---|
| Warm-up | 24 steps | 6h of trend baseline before the first buy |
| Trend lookback | 12 candles | 3h trend; longer than the noise, shorter than the regime |
| Entry threshold | 12-candle return > 0% | do not buy a falling asset |
| Re-entry threshold | 12-candle return > +1% | only a real recovery re-enters |
| Trailing stop | 5% below peak since entry | ~16x the 15-minute noise |
| Position size | 33% of total holdings | 3 assets = 99% invested, no single-asset bet |
| Post-exit cooldown | 48 steps | 12h; no churn back in |
| Last buy step | 280 | an order on the last step never fills |

## What the bot does not do

No leverage, no shorting, no martingale, no averaging down, no clock, no
randomness, no network, no fitted price levels. Every decision is a pure
function of the candles seen so far, so two runs give byte-identical
decisions.
