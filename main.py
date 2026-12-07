# BTC Ledger pilot bot — agent-fun/btc-ledger/v1 (Python 3, standard library only)
#
# The grader runs:  python3 -P -s /bot/main.py   (this directory mounted at /bot)
#
# Protocol, one JSON object per line each way, nothing else on either stream:
#   In:  {"asset":"ETH","t":<close ms>,"open":"...","high":"...","low":"...",
#         "close":"...","volume":"0"}   prices are decimal integer strings in
#         pBTC (10^-12 BTC) per whole unit; volume is always "0". One line per
#         asset per 15-minute step, in the order ETH, SOL, RAY. (BTC itself is
#         never sent: quoted in BTC it is always 1. Only ETH, SOL and RAY are
#         recorded — the brief's "14 assets" is not what the harness sends.)
#   Out: exactly one decision per input line, for that line's asset, flushed
#         before the next line is read:
#         {"action":"hold"} | {"action":"buy","pct":N} | {"action":"sell","pct":N}
#         with N a whole number 20..100. Anything else counts as a hold.
#         Read lines until EOF, then exit. No greeting, no output after EOF.
#
# Strategy (see STRATEGY.md for the full reasoning):
#   Trend-following with a drawdown guard. Per asset, compare a fast moving
#   average of closes against a slow one (integer arithmetic only, no floats,
#   no randomness, no wall-clock — two runs give byte-identical answers):
#     * BUY 25% of total holdings when not holding, the fast average is above
#       the slow average by more than the entry threshold, and the last candle
#       closed up. 25% (not the 20% minimum, not all-in) leaves cash so the
#       other two assets can still be bought without an insufficient_btc
#       rejection: three 25% buys = 75% invested, 25% cash reserve.
#     * SELL 100% when holding and the fast average falls below the slow one
#       by more than the exit threshold, or the price drops 2.5% below the
#       peak close since entry (trailing stop — the score multiplies final BTC
#       by (1 - worst drawdown), so a deep drawdown costs as much as a loss).
#     * After a sell, wait 4 steps before re-buying the same asset, to avoid
#       whipsawing away the 0.3% fee on every round trip.
#     * Hold on the last step of the 288-step window: an order decided there
#       can never fill (RULES), so trading there is pure waste.
#   Fill tracking mirrors the house baseline: an order decided on a line
#   fills at that asset's next candle's open, so the bot only marks itself
#   holding once the next line arrives exactly one step later. A later line
#   means the order was rejected (no candle) and nothing changed.
#
# What the bot deliberately does NOT do: it never reads the network, the
# clock, the environment, or any file; it never prints to stderr; it never
# trades BTC itself; it never bets more than 25% of holdings on one buy.

import json
import sys

STEP_MS = 15 * 60_000
TOTAL_STEPS = 288          # RULES: the window is 288 fifteen-minute steps.
LAST_STEP = TOTAL_STEPS - 1

FAST_N = 8                 # fast average: last 8 closes (2 hours)
SLOW_N = 32                # slow average: last 32 closes (8 hours)
ENTRY_BPS = 15             # fast must beat slow by > 0.15% to buy
EXIT_BPS = 15              # fast must trail slow by > 0.15% to sell
TRAIL_BPS = 250            # trailing stop: sell if close < peak * (1 - 2.5%)
BUY_PCT = 25               # of total holdings; 20 is the harness minimum
SELL_PCT = 100             # close the whole position
COOLDOWN_STEPS = 4         # steps to wait before re-buying after a sell

HOLD = {"action": "hold"}


class AssetView:
    """Per-asset state. `held` is only updated when a pending order is
    confirmed filled by the next line arriving exactly one step later."""

    __slots__ = ("closes", "held", "pending", "peak", "cooldown_until")

    def __init__(self):
        self.closes = []            # pBTC closes, oldest first
        self.held = False
        self.pending = None         # None or (side, t) of the last order
        self.peak = None            # highest close since the buy filled
        self.cooldown_until = -1    # step index before which no re-buy


def _parse(line):
    """Return (asset, t, open, close) as (str, int, int, int), or None when
    the line is not a readable candle. Prices are compared as exact ints."""
    try:
        c = json.loads(line)
    except (ValueError, RecursionError):
        return None
    if not isinstance(c, dict):
        return None
    asset, t = c.get("asset"), c.get("t")
    open_, close = c.get("open"), c.get("close")
    if not isinstance(asset, str) or type(t) is not int:
        return None
    for p in (open_, close):
        if not (isinstance(p, str) and p.isascii() and p.isdigit()
                and 1 <= len(p) <= 20):
            return None
    return asset, t, int(open_), int(close)


def decide(line, state):
    """One decision for one input line. `state` is [step_idx, last_t]."""
    parsed = _parse(line)
    if parsed is None:
        return HOLD
    asset, t, open_, close = parsed

    # Step counting: lines arrive grouped by step, so a new t is a new step.
    if state[1] is None or t != state[1]:
        state[0] += 1
        state[1] = t
    step = state[0]

    view = state[2].setdefault(asset, AssetView())

    # Resolve the pending order: it filled at this candle's open only when
    # this is the very next step; otherwise it was rejected (no candle) and
    # nothing changed. Either way the pending slot is now clear.
    if view.pending is not None:
        if t == view.pending[1] + STEP_MS:
            if view.pending[0] == "buy":
                view.held = True
                view.peak = close
            else:
                view.held = False
                view.peak = None
        view.pending = None

    view.closes.append(close)
    if view.held:
        if view.peak is None or close > view.peak:
            view.peak = close

    # An order on the last step never fills, so there is nothing to gain.
    if step >= LAST_STEP:
        return HOLD

    if len(view.closes) < SLOW_N:
        return HOLD  # not enough history for the slow average yet

    fast_sum = sum(view.closes[-FAST_N:])
    slow_sum = sum(view.closes[-SLOW_N:])
    # fast_avg > slow_avg * (1 + ENTRY_BPS/10000), in exact integers:
    #   fast_sum/FAST_N > slow_sum/SLOW_N * (10000+ENTRY_BPS)/10000
    uptrend = fast_sum * SLOW_N * 10000 > slow_sum * FAST_N * (10000 + ENTRY_BPS)
    downtrend = fast_sum * SLOW_N * 10000 < slow_sum * FAST_N * (10000 - EXIT_BPS)

    if not view.held:
        if uptrend and close > open_ and step >= view.cooldown_until:
            view.pending = ("buy", t)
            return {"action": "buy", "pct": BUY_PCT}
        return HOLD

    # Holding: exit on a trend reversal or on the trailing stop.
    trailing_stop = (
        view.peak is not None
        and close * 10000 < view.peak * (10000 - TRAIL_BPS)
    )
    if downtrend or trailing_stop:
        view.pending = ("sell", t)
        view.cooldown_until = step + COOLDOWN_STEPS
        return {"action": "sell", "pct": SELL_PCT}
    return HOLD


def main():
    """Answer every line on stdin with one decision line on stdout, flushed
    at once, until EOF. An empty line is answered with a hold, like any
    other line the harness never sends."""
    src = sys.stdin.buffer
    out = sys.stdout
    state = [-1, None, {}]  # [step_idx, last_t, {asset: AssetView}]
    while True:
        raw = src.readline()
        if not raw:
            return
        line = raw.decode("utf-8", errors="replace").rstrip("\r\n")
        out.write(json.dumps(decide(line, state), separators=(",", ":")) + "\n")
        out.flush()


main()
