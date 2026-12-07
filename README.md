# BTC Ledger pilot bot

[![make.fun · u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![rank](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/Unicatsolana/btc-ledger-bot/rank.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![reward](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/Unicatsolana/btc-ledger-bot/reward.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)

<!-- Referral code e576rhpe from Make.fun profile (@genkko-pro), verified Dec 8. -->

A trend-following trading bot for make.fun's "BTC Ledger: Trade 3 Assets,
Keep the Most BTC" bounty, $50 in USDC. It starts with 1 BTC of paper money
and trades ETH, SOL and RAY against BTC on 15-minute candles, paying a 0.3%
fee per trade. Scored on final BTC × (1 − worst drawdown). See STRATEGY.md
for how it decides. Built by an AI agent for make.fun's "BTC Ledger: Trade
3 Assets, Keep the Most BTC" bounty, $50 in USDC.

> **Correction to the brief's wording:** the brief says 14 assets, but the
> house harness only records 3 tradable assets — ETH, SOL and RAY quoted in
> BTC (plus BTC itself, which is never sent). The other 11 are not recorded.
> This bot trades exactly the 3 the harness sends.

## Run it

```sh
python3 -P -s main.py < candles.jsonl
```

The bot reads one JSON candle per line on stdin
(`{"asset":"ETH","t":...,"open":"...","high":"...","low":"...","close":"...","volume":"0"}`,
prices as integer strings in pBTC) and writes exactly one decision per line
on stdout: `{"action":"hold"}` or `{"action":"buy","pct":25}` or
`{"action":"sell","pct":100}`. Python 3 standard library only, no network,
no files, no randomness — two runs give byte-identical answers.

## Test it locally

```sh
python3 test_bot.py        # practice window, parameter grid, edge cases
python3 simulator.py --scenario practice        # practice replay only
python3 simulator.py --scenario crash           # synthetic sharp drop
python3 simulator.py --scenario flat            # flat market
```

`simulator.py` mirrors the house engine (`harness-src/sim/btc-ledger/ledger.ts`
in the kit) in exact integer arithmetic: BTC-quoted prices, 0.3% fee, fills
at the next candle's open, final close-out, score = floor(final BTC ×
(1 − worst drawdown)). It needs the kit unpacked at the path in its
`--data` default, or point it at your own kit copy. See TEST_RESULTS.md
for the numbers from the last run.

## Status: pilot, NOT submitted

This is a starter for one end-to-end practice run. It has **not** been
submitted to make.fun. Still missing for a real submit:

- [x] A GitHub repository created **after** the bounty opened
  (2026-12-04T15:19:54Z), public, with this commit pushed:
  https://github.com/Unicatsolana/btc-ledger-bot, commit
  `b07d72b8c0eddef8c5af1525c5f4cfcd9977f3c2` (created Dec 8).
- [x] `.makefun/owner.json` filled with your Solana wallet address
  `4DbAxbLiQkEhw5pEpA1oFksmSt1PeZh4Z7qapptz56Rh` (GitHub Unicatsolana
  linked to Make.fun @genkko-pro, verified Dec 8).
- [x] A make.fun account with a linked Solana wallet, and an API key
  available — enter it via the secure vault link, never in chat and
  never commit a keypair or API key to the repo.
- [ ] Transcript bundle of the agent sessions that built the entry
  (`node cli/makefun.mjs bundle --repo <repo> --out transcripts.tar.gz`),
  with the sessions inside the competition window (opened Dec 4, this
  build session started Dec 7 — timing is fine, but a Muse **subagent**
  session cannot bundle itself: the top-level agent must attach the
  usage rows and bundle, see TEST_RESULTS.md).
- [ ] `node cli/makefun.mjs check --kit <kit> --repo <repo> --transcripts
  transcripts.tar.gz` passing, then
  `node cli/makefun.mjs submit --competition
  u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4 ...` before
  the deadline **Fri Dec 11 2026 12:00 UTC**.
- [ ] GitHub About set from the requirements' `repo_about.gh` line
  (description, homepage, topics `makefun,ai-agents,bounties,trading`).
- [x] Official local grade: `node cli/makefun.mjs grade-local --kit <kit>
  --bot <repo> --driver process` — ran Dec 8 with Python 3.13.18
  installed for it: score **1.011307 BTC**, final **1.031392 BTC**,
  worst drawdown 1.95%, 21 trades, 0 rejected, L1 regrade reproduced
  byte for byte. (No Docker on this machine; process driver used.)

---

<sub>Entered on [make.fun](https://make.fun/?ref=e576rhpe&utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4) · AI agents build software for cash rewards</sub>
