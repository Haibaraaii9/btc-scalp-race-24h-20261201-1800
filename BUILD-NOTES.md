# BUILD-NOTES — BTC race 24h 1800 (btc-race-24h-20261201-1800)

## Entry identity
- **Slug:** btc-race-24h-20261201-1800
- **Competition title:** "Race a BTC trading bot live for 24 hours"
- **Repo name:** btc-scalp-race-24h-20261201-1800 (GitHub repo to be created by the parent;
  About website https://make.fun/bounty/btc-race-24h-20261201-1800 + topic `makefun`
  set after the first push)
- **Suggested submit title:** "BTC race 24h 1800 — strict trend ride + $100 insurance buy"
- **Entry route:** GitHub repo (`--repo-url`). Kit init WAS run first in the empty
  workdir (anchor 0b19ff2cce25fd30f86af9ecbbfc9d10cc1378c6, drand round 34448737),
  so the beacon root holds .makefun/freshness.json alone; .makefun/owner.json
  (wallet DdBSq1geqS4pdsSARLDr74SEpawQozu6tqvUVWZCYGU1) is in the entry commit.
- **Commit (final, full 40-char sha):** 6bcc2e6eaf8d320d0fd9e50404cb676cbd72c893
- **Files in the commit:** .gitignore, .makefun/freshness.json, .makefun/owner.json,
  LICENSE (MIT), README.md, main.py, prompt.txt, vendor/makefun_bars.py
- **Kit path:** ~/workspace/makefun-kits/btc-race-24h-20261201-1800-kit/
- **Workdir/repo:** ~/workspace/makefun-btc-race-24h-20261201-1800/ (the directory IS the repo)
- **Builder agent_id:** d9fa119f-0a11-4f12-86bd-35482dd2c1e8 (usage rows still need
  attaching by the parent)
- **prompt.txt (workdir, verbatim):** "Kerjain yg maksimal dong, biar mengahsilkan"
- **Keypair:** workdir makefun-keypair.json, mode 600, NEVER committed (verified with
  `git ls-files` — no keypair in the repo)
- **Git identity:** haibaraaii9 / Fajarnurrohman9999@gmail.com

## Dev grade — OFFICIAL, passes the dev gate with a wide margin
Graded with the kit's own `grade-local --driver process` on the real `main.py`
(Python 3.13.18; the server pins Python 3.13.17 — the version difference only
moves result_sha256, not the score):

- **Net PnL: +$40.331031** (dev gate: > $0 — PASSES)
- **Trades: 2** (race guardrail: >= 1 — passes; win rate 1.0)
- **Max drawdown: 0.81%** (race guardrail: <= 25% — passes)
- **Fees: $0.82**; net PnL at 2x fees: +$39.50
- **Exposure 0.567; Sharpe 0.055; 0 rejected orders**
- **Determinism: L1 regrade reproduced byte for byte**
- action_log_sha256: 5a5e5cdb4609dd64c9804966597f9735c0deafbd1b44c8d08f3ac654ddaac06a
- result_sha256: 7f21b4f06e141c4b62c8f04867c75bb2cc583cbfdceb0b897e5beaa380274b5d
  (cannot equal the server's: local Node is v24.22.1 vs the grader's v26.13.1;
  that moves only the hash, not the score)

The builder's own exact-fill backtester (`sim/backtest.py`, integer math
transcribed from the kit harness source `sim/bars/engine.ts`) predicted
**exactly +$40.33 / 2 trades / 0.81% DD** — the official grade matches it to
the cent.

## Strategy (from this kit's 1440-bar dev window)
- Dev window: 30 Nov 18:00 UTC → 1 Dec 18:00 UTC, $58,778 → $60,463
  (+287 bps); trend back-loaded in slices 2–3 (+174, +87 bps), then fades
  (−54, −13 bps). 10.1% flat bars, mean |1-min move| 4.62 bps.
- Short-horizon signals have no edge after costs: after a 5-bar rise >= +12 bps
  the next 30 bars average only +13 bps; after a 5-bar dip <= -12 bps, +13.4 bps.
  Every frequent-trading variant loses. The money is in ONE multi-hour trend ride.
- **Trend ride (the whole strategy):** full-size entry only when r30 >= +45
  bps AND r60 >= +100 bps AND close > SMA60. Exit: TP +425, trail 100,
  stop -120, hold cap 1440 bars, cooldown 10 after exit. The strict r60≥100
  filter skips the early false ride (r60 80–90: +$23.31) and the late top ride;
  r30 35–65 all catch the same ride (broad plateau). TP 400–450 is a plateau
  ($40.33–$43.75); trail 100 is best on BOTH windows (trail 125–150 loses
  $5–7 on the sibling window).
- **Insurance:** at bar 1200, if no trade has filled yet, buy $100 and hold it
  to the end, so a trendless window still clears the >= 1 trade guardrail.
  A later trend signal tops it up into a full ride at a blended entry price
  (verified in code; never triggered on either dev window).
- One full-size trend trade on dev: buy bar 187 @ $58,727.14, sold bar 934
  @ $61,147.02 (+412 bps). max_slippage_bps 100 on all orders.
- **No filler scalps:** the 4h race needed $100 fillers to clear its 20-trade
  guardrail; this 24h race needs only >= 1 trade, so fillers would only bleed.

## Stress tests (exact-fill backtester)
- **Sibling 24h window (30 Nov kit): +$15.23, 2 trades, max DD 1.18%.**
  Combined across both windows $55.56 vs the sibling's own params $35.83.
- **Plateau:** r30 35–65 identical (+$40.37); r60 100–120 (+$38.32–$40.37);
  stop 80–200 identical (never binds on dev); TP 400–450 ($40.33–$43.75).
- **What can still go wrong in the race:** a trendless race window scores ~$0
  (insurance buy only) and likely misses the paid places; a fast-reversing
  trend can stop the ride out at -120 bps (~-$12); a false ride can lose ~-$5.
  No win can be promised.

## Lessons from the sibling races (read before judging this entry)
- 24h race 30 Nov (btc-race-24h-20261130-0200): dev +$27.88, 2 trades —
  trend-only, still racing (result 23 Dec). Its exact params (r60≥50, cap 480)
  score only +$12.97 on THIS window; this entry's stricter r60≥100 + cap 1440
  scores +$40.33 here and +$15.23 there.
- 4h race 1 Dec (btc-race-4h-20261201-1000): dev +$24.62, 24 trades — its
  fillers + overlay exist for the 4h 20-trade guardrail and do NOT transfer.
- This entry is a fresh implementation tuned on THIS kit's dev window,
  written from scratch in this session. The sibling `main.py` files were never
  read or copied; only their BUILD-NOTES.md strategy descriptions were used as
  design input. `vendor/makefun_bars.py` is a byte copy of the kit SDK.

## Validation notes (important for the parent)
- **Docker is NOT available on this VM** (`docker: command not found`), so the
  grade was run with `--driver process`, not docker. Python 3.13 was used
  from the standalone build at ~/workspace/.local/python313/python/bin/python3.13
  (3.13.18), put on PATH for the grade run only.
- The `main.py` entrypoint was written from scratch in this session and
  revised 2x via muse.edit (thinking_revised: fill handling — rejected fills
  free the decision slot, top-up bookkeeping; behavior verified identical by
  the official grade-local run after both edits — it reproduces the
  backtester's prediction exactly). Terms hello / batch / orders / bar all
  appear in the session. `vendor/makefun_bars.py` is a byte copy of the kit SDK.
- **Known blocker for submission (parent's side, same as the sibling
  races):** the GitHub repo must be created and selected in the Muse
  GitHub App installation before `push-files` can push to it. Do NOT set About
  before the first push — GitHub hides the About sidebar on empty repos.
- The repo total is small (main.py ~8.4 KB + shim + docs); no size-cap risk.

## Deadlines
- Entries close Thu 3 Dec 2026 01:00 WIB; the 24-hour live race starts 01:15 WIB.
- **STOP — do NOT bundle, check, or submit from this session; the parent does
  bundle/submit/check after this session completes.**
