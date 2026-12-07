# Strategy — BTC Ledger pilot bot

## The game, in one paragraph

The bot starts with 1 BTC of paper money and answers one 15-minute candle
at a time for ETH, SOL and RAY quoted in BTC. Every buy or sell pays a 0.3%
fee and must be at least 20% of total holdings. Orders fill at the next
candle's open. The score is **final BTC × (1 − worst drawdown)**: keeping
BTC matters exactly as much as not giving it back. A bot that never trades
keeps 1 BTC but ranks below every entry that traded and takes no prize, so
the bot must trade — but every trade costs 0.3% each way, so it must trade
rarely and only when the move is big enough to pay for the round trip.

## The rule

Per asset, the bot keeps the closes it has seen and compares two moving
averages — a fast one over the last 8 closes (2 hours) and a slow one over
the last 32 closes (8 hours) — using exact integer arithmetic, no floats,
no randomness, no clock.

- **Buy 25% of total holdings** when it holds none of the asset, the fast
  average is above the slow average by more than 0.15%, and the last candle
  closed up. 25% (not the 20% minimum, not all-in) leaves cash in reserve:
  three 25% buys is 75% invested, so a buy in a second or third asset is
  never rejected for insufficient BTC.
- **Sell 100%** when it holds the asset and either the fast average falls
  below the slow average by more than 0.15%, or the price drops 2.5% below
  the highest close since entry (trailing stop). The trailing stop is the
  drawdown guard: the score multiplies by (1 − drawdown), so cutting a
  loser early is worth more than hoping it recovers.
- **Wait 4 steps (1 hour) after a sell** before buying the same asset again,
  so a whipsaw does not burn the 0.3% fee twice in a row.
- **Hold until 32 closes exist** (no slow average yet) and **hold on the
  last step** of the 288-step window — an order decided there can never
  fill, so trading there is pure waste.

## What it does not do

- No leverage, no shorting (the harness has no short side), no all-in bets.
- No fitting to the practice data: the 8/32 windows, 0.15% band, 2.5%
  trailing stop and 25% size were picked as round, defensible values first
  and only checked against the practice window afterwards (see
  TEST_RESULTS.md — neighbouring parameter choices score within 0.01 BTC,
  so the result is not a knife-edge fit).
- No lookahead: a decision uses only candles up to and including the line
  just received. Fills are tracked the way the house baseline tracks them:
  an order is only counted as held once the asset's next line arrives
  exactly one step later; a later line means the order was rejected.

## Known weakness

On a flat or directionless final window the bot trades little or not at
all — and an entry with no filled trade takes no prize. The practice
window (Dec 1–4) is strongly trending in BTC terms, so 21 trades happened
there; a sideways final window would score far worse. That is the honest
trade-off of a trend system, and the reason this is a pilot, not a tuned
final entry.
