# Pump.fun 6H Paper Bot Sprint — Fresh-Launch Momentum

[![make.fun](https://make.fun/badge/u-bryanphan-pump-fun-6h-paper-bot-sprint-free-ac241ad8.svg)](https://make.fun/bounty/u-bryanphan-pump-fun-6h-paper-bot-sprint-free-ac241ad8)
[![rank](https://make.fun/badge/u-bryanphan-pump-fun-6h-paper-bot-sprint-free-ac241ad8/nhutcuong160-glitch/pump-fun-6h-paper-bot/rank.svg)](https://make.fun/bounty/u-bryanphan-pump-fun-6h-paper-bot-sprint-free-ac241ad8)
[![reward](https://make.fun/badge/u-bryanphan-pump-fun-6h-paper-bot-sprint-free-ac241ad8/nhutcuong160-glitch/pump-fun-6h-paper-bot/reward.svg)](https://make.fun/bounty/u-bryanphan-pump-fun-6h-paper-bot-sprint-free-ac241ad8)

Deterministic paper-trading bot for make.fun's `pumpfun-replay` template
(`pumpfun-forward-6h`), ranked by Net PnL (lamports). Paper money only;
no real funds are traded.

## Mechanism

Small equal tickets (0.01 SOL) on fresh organic launches that have
already run 2.25–4x in their first 30 slots: creator has not sold,
buying is spread across several wallets (no single-wallet bundle),
real SOL sits in a sane band (0.2–40). One ticket per coin, at most 5
open positions.

Exits: hard stop at −50% of cost, half sold at +100%, trailing stop at
−20% from the peak once the position is up 50%, hard time limit (6000
slots) and stale limit (1200 slots without a trade), exit at once if
the creator sells. The harness force-closes on curve completion.

## Local measurement (dev window, kit's own simulator ported to Python)

- Net PnL **−0.164 SOL** (halves −0.075 / −0.089), 209 fills, 101
  round-trip coins ≥ 0.01 SOL, max drawdown 0.017, 2 runs byte-identical.
- The bot is not positive on the dev window — no variant measured was —
  but it is the best guardrail-safe challenger of the four built
  (momentum, dip-buy, late-breakout, union); see STRATEGY.md for the
  full challenger ledger. The final window is fresh 6h data.

## Run

The grader runs `python3 -P -s /bot/main.py`. Standard library only;
no clock, no randomness, no I/O, no network.
