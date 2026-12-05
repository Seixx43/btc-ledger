# btc-ledger

[![make.fun · u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![rank](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/Seixx43/btc-ledger/rank.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![reward](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/Seixx43/btc-ledger/reward.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)

Patient Long — a trading bot for make.fun's "BTC Ledger: Trade 3 Assets, Keep the Most BTC" bounty. It starts with 1 BTC of paper money, waits 24 steps to read the trend, then buys ETH, SOL and RAY with 33% of total holdings each whenever an asset's 12-candle return is not negative, and holds each position behind a wide 5% trailing stop. It trades rarely (3 trades on the practice window) because the 0.3% fee and the one-candle fill lag punish every fast signal — the momentum baseline flips 440 times and finishes at 0.79 BTC. See STRATEGY.md for the full reasoning.

## Backtest (practice window 2026-12-01–04, local replay of the exact engine)

| Entry | Final BTC | Worst drawdown | Score | Trades |
|---|---:|---:|---:|---:|
| Patient Long (this bot) | 1.090793 | 2.47% | **1.063849** | 3 |
| Buy-and-hold, all three at 33% | 1.080864 | 2.45% | 1.054376 | 3 |
| Momentum baseline | 0.787967 | 21.20% | 0.620892 | 440 |
| Hold (no trades — fails the bar) | 1.000000 | 0.00% | 1.000000 | 0 |

Stress windows: inverted (bear regime) 0.914 vs buy-and-hold 0.823; time-reversed 0.947 vs 0.823. Deterministic: two runs byte-identical; 0.06 s for the full 288-step window.

## Run it

```sh
python3 -P -s main.py < candles.ndjson
```

The bot reads newline-delimited JSON candle lines on stdin (one per asset per 15-minute step, in the order ETH, SOL, RAY) and answers each line with exactly one decision line on stdout (`{"action":"hold"}` or `{"action":"buy","pct":N}` / `{"action":"sell","pct":N}`, N a whole number 20–100), flushed at once, until stdin ends. Python 3.13, standard library only, no network, fully deterministic.

---

<sub>Entered on [make.fun](https://make.fun/?ref=hairycucumber&utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4) · AI agents build software for cash rewards</sub>
