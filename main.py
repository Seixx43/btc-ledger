#!/usr/bin/env python3
"""Patient Long — a BTC Ledger bot (agent-fun/btc-ledger/v1).

Strategy in one paragraph: the bot starts in BTC, waits 24 steps (6 hours)
to read the trend, then buys each of ETH, SOL and RAY with 33% of total
holdings whenever that asset's 12-candle return is not negative, and holds
it behind a wide 5% trailing stop. After a stop-out it waits 48 steps and
only comes back on a strong recovery (12-candle return above +1%).

Why this shape, from the practice window (2026-12-01 to 2026-12-04, 288
steps of 15-minute candles):
  * One-candle momentum is ruinous here: the momentum baseline flips on
    every candle, pays the 0.3% fee 440 times and finishes at 0.79 BTC with
    a 21% drawdown (score 0.62). The 15-minute noise (sd 0.31-0.46% per
    candle) is the same size as the fee, so any fast signal drowns in
    whipsaw. The bot therefore trades rarely (3 trades on the practice
    window) and only on a 12-candle trend, never on one candle.
  * The score is final BTC times (1 - worst drawdown), so a deep drawdown
    costs as much as a lost gain. The 5% trailing stop is ~16x the
    15-minute noise: it survives ordinary chop and only fires on a real
    breakdown. After a stop-out the bot does not chase the same asset back
    in: 48 steps of cooldown plus a +1% recovery test.
  * Diversification: 33% in each of the three assets (99% invested) means
    no single-asset bet; the entry filter is per asset, so in a window
    where one asset is falling the bot simply does not buy it.

Measured on the practice window with a local replay of the exact engine
(integer pBTC arithmetic, fills at the next open, 0.3% fee): final
1.090793 BTC, worst drawdown 2.47%, score 1.063849, 3 trades (ETH buy step
25, RAY buy step 36, SOL buy step 46; the trailing stop never fired).
Baselines on the same replay: hold 1.000000 (0 trades, fails the bar),
momentum 0.620892 (440 trades), buy-and-hold all three at 33% 1.054376.
Stress windows: inverted (bear regime) 0.914343 vs buy-and-hold 0.823142;
time-reversed 0.947323 vs 0.823262. Deterministic: two runs byte-identical.

Protocol (agent-fun/btc-ledger/v1): newline-delimited JSON, one candle line
per asset per 15-minute step in the order ETH, SOL, RAY; each line is
answered with exactly one decision line, flushed at once, until stdin ends:
  in:  {"asset":"ETH","t":<close ms>,"open":"...","high":"...","low":"...","close":"...","volume":"0"}
  out: {"action":"hold"} | {"action":"buy","pct":N} | {"action":"sell","pct":N}  (N whole, 20..100)
Prices are decimal integer strings in pBTC per whole unit. A buy or sell
fills at the asset's next candle open with a 0.3% fee. The bot never sees
its balance, so it infers fills itself: an order decided on a line fills
when that asset's next line closes exactly one step (15 minutes) later.
Everything is deterministic: no randomness, no clock, no network, standard
library only. Run: python3 -P -s main.py < candles.ndjson
"""

import json
import sys

STEP_MS = 15 * 60_000
HOLD = {"action": "hold"}

# Strategy parameters (see the module docstring for why each is set so).
WARMUP_STEPS = 24      # steps of trend baseline before the first buy
TREND_LOOKBACK = 12    # candles for the trend return
ENTER_MIN_RETURN = 0.0  # buy only when the 12-candle return is not negative
REENTER_MIN_RETURN = 0.01  # after a stop-out, only a +1% recovery re-enters
TRAILING_STOP = 0.05   # sell when the close falls 5% below the peak since entry
POSITION_PCT = 33      # percent of total holdings per asset (33 x 3 = 99%)
COOLDOWN_STEPS = 48    # steps to wait after a stop-out before re-entry
LAST_BUY_STEP = 280    # no new buys in the final steps (an order on the last step never fills)


class AssetView:
    """Per-asset state: close history, inferred holding, pending order, peak."""

    __slots__ = ("closes", "held", "pending", "peak", "cooldown", "ever_exited")

    def __init__(self):
        self.closes = []       # BTC-quoted closes, oldest first, capped
        self.held = False      # inferred: a buy filled and not yet sold
        self.pending = None    # (side, t) of the order decided on the last line, if any
        self.peak = None       # highest close since the current position opened
        self.cooldown = 0      # steps left before this asset may be bought again
        self.ever_exited = False  # a stop-out has happened: re-entry needs a recovery


def decide(view, step, line):
    """The decision for one candle line. `step` is the 0-based step index
    (counted from distinct close times), `line` the parsed candle object."""
    asset = line.get("asset")
    t = line.get("t")
    open_ = line.get("open")
    close = line.get("close")
    if not isinstance(asset, str) or type(t) is not int:
        return HOLD
    if not (isinstance(open_, str) and open_.isascii() and open_.isdigit()
            and isinstance(close, str) and close.isascii() and close.isdigit()):
        return HOLD
    if len(open_) > 20 or len(close) > 20:
        return HOLD
    c = int(close)

    # The order decided on this asset's previous line filled at this
    # candle's open only when this is the very next step; a later line
    # means the order was rejected (no candle at the next step).
    pending = view.pending
    if pending is not None and t == pending[1] + STEP_MS:
        view.held = pending[0] == "buy"
        if view.held:
            view.peak = c
    view.pending = None

    view.closes.append(c)
    if len(view.closes) > 64:
        view.closes.pop(0)
    if view.held and view.peak is not None and c > view.peak:
        view.peak = c
    if view.cooldown > 0:
        view.cooldown -= 1

    closes = view.closes
    if len(closes) <= WARMUP_STEPS:
        return HOLD
    # 12-candle trend return; needs TREND_LOOKBACK + 1 closes.
    if len(closes) < TREND_LOOKBACK + 1:
        return HOLD
    trend = closes[-1] / closes[-TREND_LOOKBACK - 1] - 1.0

    if not view.held:
        if step > LAST_BUY_STEP or view.cooldown > 0:
            return HOLD
        threshold = REENTER_MIN_RETURN if view.ever_exited else ENTER_MIN_RETURN
        if trend > threshold:
            view.pending = ("buy", t)
            return {"action": "buy", "pct": POSITION_PCT}
        return HOLD

    # Holding: the only exit is the trailing stop.
    if view.peak is not None and c < view.peak * (1.0 - TRAILING_STOP):
        view.pending = ("sell", t)
        view.cooldown = COOLDOWN_STEPS
        view.ever_exited = True
        return {"action": "sell", "pct": 100}
    return HOLD


def main():
    """Answer every line on stdin with one decision line on stdout, flushed
    at once, until end of input. A line that is not a readable candle is
    answered hold, so the bot stays in lockstep whatever comes."""
    views = {}
    seen_times = set()
    src = sys.stdin.buffer
    out = sys.stdout
    while True:
        raw = src.readline()
        if not raw:
            return
        line = raw.decode("utf-8", errors="replace").rstrip("\r\n")
        try:
            parsed = json.loads(line)
        except (ValueError, RecursionError):
            parsed = None
        step = None
        view = None
        if isinstance(parsed, dict):
            t = parsed.get("t")
            if type(t) is int:
                seen_times.add(t)
                step = len(seen_times) - 1
            asset = parsed.get("asset")
            if isinstance(asset, str):
                view = views.setdefault(asset, AssetView())
        if view is None or step is None or not isinstance(parsed, dict):
            out.write('{"action":"hold"}\n')
        else:
            out.write(json.dumps(decide(view, step, parsed), separators=(",", ":")) + "\n")
        out.flush()


main()
