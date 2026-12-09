#!/usr/bin/env python3
"""BTC Ledger bot: relative-strength trend follower for ETH/SOL/RAY vs BTC.

Reads one JSON candle line per asset from stdin, answers one JSON decision
per line. Deterministic, standard library only, no network, no clock.
"""
import sys
import json
import math

ASSETS = ("ETH", "SOL", "RAY")
FAST = 8 # EMA span, 15m candles (2h)
SLOW = 64 # EMA span (16h)
MOM = 32 # momentum lookback (8h)
MIN_HIST = 40 # candles before first entry
ENTRY_SCORE = 0.01 # min combined signal to enter
STOP = -0.03 # hard stop from entry price
TRAIL = 0.04 # trailing exit from peak since entry
SIZE = 100 # percent of total holdings per position


class Asset:
    __slots__ = ("closes", "ema_f", "ema_s", "held", "entry_px", "peak_px",
                 "cooldown")

    def __init__(self):
        self.closes = []
        self.ema_f = None
        self.ema_s = None
        self.held = False
        self.entry_px = 0.0
        self.peak_px = 0.0
        self.cooldown = 0

    def update(self, px):
        self.closes.append(px)
        if len(self.closes) > 200:
            self.closes.pop(0)
        kf = 2.0 / (FAST + 1)
        ks = 2.0 / (SLOW + 1)
        self.ema_f = px if self.ema_f is None else self.ema_f + kf * (px - self.ema_f)
        self.ema_s = px if self.ema_s is None else self.ema_s + ks * (px - self.ema_s)
        if self.held and px > self.peak_px:
            self.peak_px = px
        if self.cooldown > 0:
            self.cooldown -= 1

    def score(self):
        """Trend score: EMA spread plus momentum, both as fractions."""
        if len(self.closes) < MIN_HIST or self.ema_s <= 0:
            return -1.0
        spread = self.ema_f / self.ema_s - 1.0
        mom = self.closes[-1] / self.closes[-1 - MOM] - 1.0
        return spread + 0.5 * mom


def main():
    state = {a: Asset() for a in ASSETS}
    out = sys.stdout
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
            asset = msg["asset"]
            px = float(msg["close"])
        except Exception:
            out.write('{"action":"hold"}\n')
            out.flush()
            continue
        st = state.get(asset)
        if st is None or px <= 0:
            out.write('{"action":"hold"}\n')
            out.flush()
            continue
        st.update(px)
        action = "hold"
        if st.held:
            pnl = px / st.entry_px - 1.0 if st.entry_px > 0 else 0.0
            draw = px / st.peak_px - 1.0 if st.peak_px > 0 else 0.0
            if pnl <= STOP or draw <= -TRAIL or st.score() < 0.0:
                action = "sell"
                st.held = False
                st.cooldown = 8
        else:
            # Enter only the strongest asset, and only if nothing is held.
            if st.cooldown == 0 and not any(s.held for s in state.values()):
                mine = st.score()
                best = max(s.score() for s in state.values())
                if mine >= ENTRY_SCORE and mine >= best:
                    action = "buy"
                    st.held = True
                    st.entry_px = px
                    st.peak_px = px
        if action == "hold":
            out.write('{"action":"hold"}\n')
        else:
            out.write(json.dumps({"action": action, "pct": SIZE}) + "\n")
        out.flush()


if __name__ == "__main__":
    main()
