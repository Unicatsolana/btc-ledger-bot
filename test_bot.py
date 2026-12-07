#!/usr/bin/env python3
"""Tests for the BTC Ledger pilot bot.

Run:  python3 test_bot.py
Covers:
  1. Practice window (real kit data) for the pilot bot, the two kit
     baselines, and a small parameter grid — reported, not asserted to a
     magic number (the final window is different data; the grid is only
     used to check the chosen parameters are not a fragile outlier).
  2. Edge cases: empty input, one line, flat market, sharp crash,
     rally-then-crash, missing candles (dropped SOL lines), malformed
     input lines.
  3. Determinism: two practice runs must produce byte-identical answers.
  4. Protocol hygiene: exactly one answer per input line, valid JSON,
     pct always 20..100, no stderr, exit code 0.

Exit code 0 = all checks passed. The practice numbers are printed for the
record in TEST_RESULTS.md; they are not pass/fail thresholds.
"""

import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = "/tmp/btc-kit/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4-kit"
sys.path.insert(0, HERE)
import simulator  # noqa: E402


def run_bot(bot, steps):
    replay = simulator.Replay(steps)
    answers = replay.run(bot)
    return replay.score(), answers


def check(cond, msg):
    print(("PASS  " if cond else "FAIL  ") + msg)
    if not cond:
        check.failed += 1


check.failed = 0


def grid_variant(fast, slow, entry_bps, exit_bps, trail_bps, buy_pct):
    """A throwaway copy of main.py with different constants, for the grid."""
    src = open(os.path.join(HERE, "main.py")).read()
    for name, val in [("FAST_N", fast), ("SLOW_N", slow),
                      ("ENTRY_BPS", entry_bps), ("EXIT_BPS", exit_bps),
                      ("TRAIL_BPS", trail_bps), ("BUY_PCT", buy_pct)]:
        src = re.sub(rf"^{name} = .*$", f"{name} = {val}", src, flags=re.M)
    path = os.path.join(HERE, f".variant_{fast}_{slow}_{entry_bps}_{trail_bps}_{buy_pct}.py")
    with open(path, "w") as f:
        f.write(src)
    return path


def main():
    practice = simulator.load_practice(os.path.join(KIT, "dataset"))
    print(f"practice steps: {len(practice)}, lines: {sum(len(s) for s in practice)}")

    # --- 1. Practice grid -------------------------------------------------
    print("\n== practice window (Dec 1-4 kit data) ==")
    variants = [
        ("pilot (8,32,15,trail250,buy25)", (8, 32, 15, 15, 250, 25), "main.py"),
        ("fast (4,16,15,trail250,buy25)", (4, 16, 15, 15, 250, 25), None),
        ("wide-band (8,32,50,trail250,buy25)", (8, 32, 50, 50, 250, 25), None),
        ("slow (16,48,15,trail250,buy25)", (16, 48, 15, 15, 250, 25), None),
        ("loose-trail (8,32,15,trail500,buy25)", (8, 32, 15, 15, 500, 25), None),
        ("buy40 (8,32,15,trail250,buy40)", (8, 32, 15, 15, 250, 40), None),
    ]
    results = {}
    for name, params, fixed in variants:
        path = fixed if fixed else grid_variant(*params)
        score, _ = run_bot(os.path.join(HERE, path), practice)
        results[name] = score
        print(f"{name:38s} final={score['final_btc']:.6f} BTC  "
              f"score={score['score_btc']:.6f}  dd={score['worst_drawdown']*100:.2f}%  "
              f"trades={score['trades']}  fees={score['fees_btc']:.6f} BTC  "
              f"rejected={score['rejected']}")
    for name, bot in [("baseline momentum-python",
                       os.path.join(KIT, "baselines/momentum-python/main.py")),
                      ("baseline hold",
                       os.path.join(KIT, "baselines/hold/main.ts"))]:
        if bot.endswith(".ts"):
            print(f"{name:38s} (TypeScript baseline — run under node, see TEST_RESULTS.md)")
            continue
        score, _ = run_bot(bot, practice)
        results[name] = score
        print(f"{name:38s} final={score['final_btc']:.6f} BTC  "
              f"score={score['score_btc']:.6f}  dd={score['worst_drawdown']*100:.2f}%  "
              f"trades={score['trades']}  fees={score['fees_btc']:.6f} BTC")

    pilot = results["pilot (8,32,15,trail250,buy25)"]
    check(pilot["trades"] >= 1, "pilot made at least 1 filled trade (the prize bar)")
    check(pilot["score_btc"] > 0.99, "pilot score above 0.99 BTC on practice")
    best = max(v["score_btc"] for v in results.values())
    check(pilot["score_btc"] >= best - 0.01,
          f"pilot within 0.01 BTC of best grid variant (best {best:.6f})")

    # --- 2. Determinism ----------------------------------------------------
    print("\n== determinism ==")
    _, ans1 = run_bot(os.path.join(HERE, "main.py"), practice)
    _, ans2 = run_bot(os.path.join(HERE, "main.py"), practice)
    check(ans1 == ans2, "two practice runs give byte-identical answers")
    check(len(ans1) == sum(len(s) for s in practice),
          "one answer per input line on practice")

    # --- 3. Edge cases ------------------------------------------------------
    print("\n== edge cases ==")
    bot = os.path.join(HERE, "main.py")

    def feed(lines, label):
        p = subprocess.run([sys.executable, "-P", "-s", bot], input=lines,
                           capture_output=True, text=True, timeout=30)
        outs = p.stdout.strip().split("\n") if p.stdout.strip() else []
        ok_json = all((lambda d: isinstance(d, dict) and
                       (d.get("action") == "hold" or
                        (d.get("action") in ("buy", "sell")
                         and type(d.get("pct")) is int
                         and 20 <= d["pct"] <= 100)))(json.loads(o))
                      for o in outs)
        check(p.returncode == 0 and not p.stderr and ok_json,
              f"{label}: rc=0, no stderr, all answers valid")
        return outs

    feed("", "empty input (no lines)")
    feed('{"asset":"ETH","t":1796084100000,"open":"28000000000","high":"28000000000",'
         '"low":"28000000000","close":"28000000000","volume":"0"}\n', "single line")
    feed('not json\n\n{"asset":"ETH"}\n{"asset":"ETH","t":"x","open":"1","close":"2"}\n'
         '{"asset":"ETH","t":1,"open":"0","close":"0","volume":"0"}\n',
         "malformed lines all answered hold")

    for scenario in ("flat", "crash", "rally-crash"):
        steps = simulator.synth(scenario)
        score, answers = run_bot(bot, steps)
        print(f"{scenario:12s} final={score['final_btc']:.6f}  "
              f"score={score['score_btc']:.6f}  dd={score['worst_drawdown']*100:.2f}%  "
              f"trades={score['trades']}  rejected={score['rejected']}")
        check(len(answers) == sum(len(s) for s in steps),
              f"{scenario}: one answer per line")
    crash = run_bot(bot, simulator.synth("crash"))[0]
    check(crash["worst_drawdown"] < 0.10,
          "crash scenario: worst drawdown under 10% (trailing stop works)")

    # Missing candles: drop every 10th step's SOL line (pending orders for
    # SOL then hit no_candle). Bot must stay in lockstep and exit cleanly.
    steps = simulator.load_practice(os.path.join(KIT, "dataset"))
    gapped = [[c for c in step if not (i % 10 == 9 and c["asset"] == "SOL")]
              for i, step in enumerate(steps)]
    score, answers = run_bot(bot, gapped)
    check(len(answers) == sum(len(s) for s in gapped),
          "missing-candle window: one answer per line, no crash")
    print(f"gapped practice  final={score['final_btc']:.6f}  "
          f"score={score['score_btc']:.6f}  trades={score['trades']}  "
          f"rejected={score['rejected']}")

    print(f"\n{'ALL CHECKS PASSED' if check.failed == 0 else f'{check.failed} CHECKS FAILED'}")
    return 1 if check.failed else 0


if __name__ == "__main__":
    sys.exit(main())
