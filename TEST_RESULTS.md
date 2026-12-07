# Test results — BTC Ledger pilot bot

Run: `python3 test_bot.py` in this directory, Dec 7 2026. All checks passed.
Simulator: `simulator.py`, an exact-integer mirror of the house engine
(`harness-src/sim/btc-ledger/ledger.ts` in the kit) — BTC-quoted prices,
0.3% fee, fills at the next candle's open, final close-out, score =
floor(final BTC × (1 − worst drawdown)). Practice data is the kit's own
practice window (Dec 1 00:15Z – Dec 4 00:00Z, 288 steps, 864 lines).

## Practice window (kit data) — the headline numbers

| Bot | Final BTC | Score (BTC) | Worst DD | Trades | Fees (BTC) | Rejected |
|---|---|---|---|---|---|---|
| **Pilot (8,32,15,trail250,buy25)** | **1.031392** | **1.011307** | **1.95%** | **21** | 0.017996 | none |
| loose-trail (8,32,15,trail500,buy25) | 1.032888 | 1.012773 | 1.95% | 19 | 0.016478 | none |
| buy40 (8,32,15,trail250,buy40) | 1.035659 | 1.010436 | 2.44% | 16 | 0.021576 | insufficient_btc×3, no_position×2 |
| slow (16,48,15,trail250,buy25) | 1.023072 | 0.994623 | 2.78% | 17 | 0.014951 | none |
| wide-band (8,32,50,trail250,buy25) | 1.022573 | 0.991965 | 2.99% | 13 | 0.011968 | none |
| fast (4,16,15,trail250,buy25) | 1.009961 | 0.966724 | 4.28% | 44 | 0.034079 | none |
| baseline momentum-python (kit) | 0.787967 | 0.620892 | 21.20% | 440 | 0.232408 | — |
| baseline hold (kit, via node) | 1.000000 | 1.000000 | 0.00% | 0 | 0 | none |

Notes:

- The pilot is **not** the best grid variant (loose-trail scores 0.0015 BTC
  higher), but it is within 0.0015 BTC of it — the choice is not a
  knife-edge fit. The tighter 2.5% trailing stop was kept because it
  protects the drawdown multiplier that the score depends on.
- `buy40` earns more final BTC but pays for it with 5 rejected orders and
  a deeper drawdown — this is why the pilot buys 25%, not 40%.
- The kit's own momentum baseline churns itself to death: 440 trades,
  0.232 BTC in fees, −21% drawdown. The pilot is materially different from
  it (multi-candle averages, trailing stop, cooldown, 25% sizing), so it
  is not a copy of the baseline.
- Context: on the practice window all three assets rose 7–10% against BTC
  (their USD prices fell, BTC's fell faster), so a trending market flattered
  every trend system. The final window (Dec 11–14) is different, unrecorded
  data — practice scores do not count toward the places.

## Synthetic scenarios (BTC-quoted candles generated locally)

| Scenario | Final BTC | Score (BTC) | Worst DD | Trades |
|---|---|---|---|---|
| flat (all closes constant) | 1.000000 | 1.000000 | 0.00% | 0 |
| crash (−0.4%/candle from step 40) | 0.981073 | 0.961788 | 1.97% | 6 |
| rally-crash (+0.3% then −0.5%/candle) | 1.192533 | 1.162117 | 2.55% | 6 |

The crash case is the point of the trailing stop: a buy-and-hold entry
would lose roughly 60% in that scenario; the pilot exits early and keeps
the drawdown under 2%.

## Edge cases — all passed

- Empty input: exits 0, no output, no stderr.
- Single line: one hold, exit 0.
- Malformed lines (not JSON, empty line, wrong types, zero prices): every
  line answered with a hold, exit 0, no stderr.
- Missing candles: every 10th step's SOL line dropped from the practice
  window — bot stays in lockstep, 21 trades, 2 `no_candle` rejections
  handled, final 1.029272 BTC, score 1.007152.
- Determinism: two practice runs produce byte-identical answer streams
  (required — the grader runs every entry twice and unranked entries
  whose runs differ).
- Protocol hygiene: exactly one answer per input line (864/864), every
  answer valid JSON, every `pct` in 20..100, nothing on stderr, exit 0.
  Grader-style invocation `python3 -P -s main.py` verified.

## Known limitation

Flat market = 0 trades. If the final window is directionless, the bot may
make few or no filled trades — and an entry with no filled trade takes no
prize even if it keeps its 1 BTC. That is the honest trade-off of this
trend system.

## NOT run — official local grade (blocked on this machine)

`node cli/makefun.mjs grade-local --kit <kit> --bot <repo>` could not run
here:

- `--driver docker`: Docker is not installed (`spawnSync docker ENOENT`).
- `--driver process`: needs `python3.13` on PATH; this machine has Python
  3.12.3 only, and `python3.13` is not in apt (would need the deadsnakes
  PPA or a source build).

The kit did verify before grading ("kit … verified 17 files", "dataset …
288 steps … 864 candle lines", "bot … 11 entries"), then stopped at the
sandbox driver. The simulator above is the substitute verification — it
re-implements the house `ledger.ts` engine line-for-line in integers —
but it is **not** the official grade. Run `grade-local` on a machine with
Docker or Python 3.13 before submitting.

## Transcript / submit caveat (read before submitting)

This pilot was built by a **Muse subagent**. Per the kit's RULES, a Muse
subagent cannot attach its own usage rows (Muse writes them only once its
run completes) and does not bundle or submit. The top-level agent that
started this run must attach the usage rows for its own session **and**
this subagent's session, then run `bundle` — and the bundle must show at
least 30% of counted lines tracing to the sessions, the entrypoint
included, at least 5 assistant turns with text/thinking, and a file
revised across at least 2 assistant messages. Timing is fine: the bounty
opened 2026-12-04T15:19:54Z and this build session started Dec 7, inside
the window. `handed_over_places` for this bounty is `none`: a handed-over
(not recorded) session ranks but takes **no paid place**, so the build
must be bundled from recorded sessions, not handed over.
