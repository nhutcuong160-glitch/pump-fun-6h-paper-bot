# STRATEGY.md — Pump.fun 6H Paper Bot Sprint

## Chosen bot (repo/strategy.py, defaults)

Fresh-launch momentum: 0.01 SOL tickets on coins already up 2.25–4x
in their first 30 slots, organic tape only (creator not sold, top
buyer ≤ 95%, 0.2–40 real SOL, ≤ 20 distinct buyers). Exits: hard stop
−50%, half at +100%, trailing stop −20% from peak once up 50%,
max hold 6000 slots, stale 1200 slots, exit at once on creator sell.

## Measurement ledger (local port of the kit's own simulator)

All numbers are the kit's dev window (24h, 2026-11-02 → 2026-11-03,
1222 universe coins), run through `tools/replay.py` — a Python port
of `baselines/pilot/sniper/tools/sim.ts` driving the real kit shim
and the real bot code. Net in SOL; halves = net on first/second half
of the dev window by create slot; rt = round-trip coins ≥ 0.01 SOL.

| variant | net | worst half | rt coins | maxDD | verdict |
|---|---|---|---|---|---|
| A momentum 2.0 (defaults) | −0.181 | −0.094 | 144 | 0.024 | baseline |
| A stake 0.02 | −0.339 | −0.180 | 144 | 0.045 | bigger tickets scale losses |
| A stake 0.03 | −0.495 | −0.266 | 144 | 0.067 | worse |
| A tp_half 2.0, trail 0.8 | −0.195 | −0.123 | 144 | 0.020 | worse net, better half 1 |
| A max_age 60 | −0.191 | −0.100 | 146 | 0.025 | no gain |
| A hard_stop 0.6, arm 1.3, trail 0.8 | −0.204 | −0.132 | 144 | 0.021 | worse |
| A min_runup 2.25 | −0.173 | −0.089 | 101 | 0.019 | better |
| A min_runup 2.1 | −0.179 | −0.094 | 126 | 0.024 | ~baseline |
| A min_runup 2.4 | −0.131 | −0.086 | 79 | 0.017 | better net, coin-cliff risk |
| **A min_runup 2.25 + tp 2.0 + trail 0.8 — CHOSEN** | **−0.164** | **−0.089** | **101** | **0.017** | best safe net + worst half |
| A 2.25 + tp 2.0 + trail 0.8 + max_age 45 | −0.174 | −0.099 | 103 | 0.018 | worse |
| A 2.35 + tp 2.0 + trail 0.8 | −0.136 | −0.069 | 83 | 0.015 | best halves, coin-cliff risk |
| A 2.25 + tp 2.0 + trail 0.8 + hard_stop 0.55 | −0.166 | −0.093 | 101 | 0.017 | ~tie |
| A 2.25 + tp 2.0 + trail 0.8 + max_buyers 30 | −0.185 | −0.108 | 115 | 0.019 | worse |
| B dip-buy (peak 3x, pullback 25%) | −0.024 | −0.024 | 7 | 0.003 | best net, fails guardrail |
| B loose (peak 2.0, pullback 15%, age 200) | −0.059 | −0.040 | 53 | 0.007 | fails guardrail in final |
| B loose3 (peak 2.0, pullback 10%, age 300) | −0.094 | −0.065 | 71 | 0.009 | ~18 final coins, too few |
| B loosest (peak 1.8, pullback 5%, age 400) | −0.166 | −0.092 | 144 | 0.017 | tie with A, worse halves |
| C late breakout 4–8x, 0.02 SOL | −0.083 | −0.074 | 22 | 0.009 | fails guardrail in final |
| C loose (runup 3.0, age 90) | −0.177 | −0.127 | 51 | 0.019 | fails guardrail in final |
| D union (momentum OR dip) | −0.205 | −0.105 | 133 | 0.022 | dip leg adds losers |

Kit pilots on the same window (prior task, same dataset): momentum
−9.387 SOL (fails drawdown guardrail), reversion −4.016 SOL, sniper
−0.490 SOL. The chosen bot beats every pilot and every challenger
on net among guardrail-safe variants.

## Why not the better-net variants

- min_runup 2.35/2.4 measure better (−0.136/−0.131) but only 83/79
  dev coins → ~21/~20 expected in the 6h final window, i.e. roughly
  a coin-flip on the 20-coin guardrail. The chosen 101 dev coins
  → ~25 expected, a safer margin.
- B at its best nets −0.024 but with 7 dev coins it cannot meet the
  guardrail in any 6h window; its loosened forms stay under it.

## Honest limits

- No variant is positive on the dev window. The final window is fresh
  6h data; the dev score is not a forecast (the kit's own docs say the
  same about grade-local --stress). The pick maximises worst-half net
  among variants that clear the guardrail with margin.
- grade-local was NOT run: this turn must not run any kit CLI command,
  and the machine has no docker and no python3.13 (driver process
  needs it). The local port reproduces the kit pilots' simulator and
  reproduces the prior task's bot byte-for-byte (net −0.180635, action
  sha c41c2cb779be), which is the available cross-check.
- Determinism: the chosen bot was run twice on the full dev window;
  both runs gave net −0.164352 SOL and the same action sha (see ENTRY.md).
