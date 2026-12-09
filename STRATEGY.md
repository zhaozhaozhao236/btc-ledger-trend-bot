# Strategy

Relative-strength trend following across ETH, SOL and RAY quoted in BTC,
on 15-minute candles. The score rewards final BTC times one minus the
worst drawdown, and every trade pays 0.3%, so the bot trades rarely and
only when one asset is clearly outrunning BTC.

- Per asset, track an 8-candle and a 64-candle EMA of the BTC-quoted
  close, plus 32-candle (8h) momentum.
- Signal = EMA spread (fast/slow - 1) + 0.5 * momentum.
- After a 40-candle warm-up, if nothing is held, buy the single
  strongest asset at 100% of holdings when its signal reaches +1%.
  Holding one asset at a time keeps the drawdown term contained and
  avoids paying the fee on three correlated positions.
- Exit the whole position when any of these fires: -3% hard stop from
  the entry close, -4% trailing drop from the peak close since entry,
  or the trend signal falls back below zero. Then cool down 8 candles
  before re-entering.
- Deterministic: no clock, no randomness, no network, standard library
  only. One JSON decision per input line.

On the kit's practice window (288 steps, house rules replayed locally)
this finished at 1.0805 BTC with a 3.41% worst drawdown (score 1.0437)
from 4 filled trades, versus 1.0874 / 1.0635 / 1.0895 for holding ETH /
SOL / RAY outright (which carry far deeper intra-window drawdowns).
