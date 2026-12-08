# Pump.fun 6H Paper Bot — fresh-launch momentum, tuned on the dev window
# agent-fun/replay/v2, Python stdlib only.
#
# Mechanism: most new coins bleed out; a few run 2-15x. Buy small equal
# tickets (0.01 SOL) on fresh organic launches that have ALREADY run
# 2.25-4x in their first 30 slots, cut losers at -50%, bank half at
# +100%, let the rest ride with a trailing stop (-20% from peak once up
# 50%). The upside lives in the gradual runners, not in scalping
# through 2.5% round-trip fees.
#
# Why these numbers (measured on the kit's dev window with a local port
# of the kit's own simulator; see STRATEGY.md for the full ledger):
# min_runup 2.25 beats 2.0 (-0.164 vs -0.181 SOL) while keeping 101
# round-trip coins on dev (~25 expected in the 6h final window, above
# the 20-coin guardrail). Tighter exits (half at +100%, trail -20%)
# beat the wide exits on the worst half (-0.089 vs -0.094). Bigger
# tickets only scale the losses. A dip-buy challenger and a late-
# breakout challenger both measured worse on their worst half and
# failed the guardrail at their best settings.
#
# Deterministic by construction: no clock, no randomness, no I/O, no
# iteration over sets of strings (dicts keep insertion order).

LAMPORTS = 1_000_000_000
BPS = 10_000
CURVE_FEE_BPS = 95 + 30  # protocol + creator bps, charged on each side


class Params:
    # Entry.
    max_age = 30                    # slots since CreateEvent
    min_real_sol = 200_000_000      # 0.2 SOL
    max_real_sol = 40_000_000_000   # 40 SOL
    max_buyers = 20                 # distinct non-creator buyers seen
    max_top_share = 0.95            # largest single buyer share of buy SOL
    max_runup = 4.0                 # price / create price, at most
    min_runup = 2.25                # price / create price, at least
    min_buys_seen = 1               # buy trades seen before entry
    stake = 10_000_000              # 0.01 SOL per ticket
    min_buy = 10_000_000            # 0.01 SOL: guardrail round-trip floor
    # Exits.
    hard_stop = 0.50        # exit when value < 50% of cost
    trail_arm = 1.50        # trailing stop arms once value >= 150% of cost
    trail = 0.80            # exit when value < 80% of peak value
    tp_half_at = 2.00       # sell half the tokens once value >= 200% of cost
    max_hold = 6000         # slots
    stale = 1200            # slots without a trade
    cooldown = 150          # slots after an exit before re-entry
    max_entries = 1         # entries per coin over the run
    max_new_per_batch = 4
    max_open = 5


class _Tape:
    __slots__ = ("created", "creator", "create_price", "buyers", "buy_sol",
                 "top_buyer", "buys", "last_trade_slot", "creator_sold",
                 "entries", "last_exit")

    def __init__(self):
        self.created = None
        self.creator = None
        self.create_price = 0.0
        self.buyers = {}          # wallet -> buy SOL (non-creator only)
        self.buy_sol = 0.0
        self.top_buyer = 0.0
        self.buys = 0
        self.last_trade_slot = -1
        self.creator_sold = False
        self.entries = 0
        self.last_exit = -10 ** 12


class _Held:
    __slots__ = ("opened", "peak", "took_half", "last_trade_slot")

    def __init__(self, opened):
        self.opened = opened
        self.peak = 0             # best close value seen, lamports
        self.took_half = False
        self.last_trade_slot = -1


def _sell_proceeds(tokens, vq, vt, tx_fee):
    """Lamports back from selling `tokens` against virtual reserves."""
    if tokens <= 0 or vt <= 0 or vq <= 0:
        return 0
    q = (tokens * vq) // (vt + tokens)
    fee = (q * CURVE_FEE_BPS + BPS - 1) // BPS
    return q - fee - tx_fee


def create_bot(p=None):
    p = p or Params()
    tapes = {}
    held = {}
    tx_fee = None

    def tape_of(mint):
        t = tapes.get(mint)
        if t is None:
            t = _Tape()
            tapes[mint] = t
        return t

    def on_batch(state, batch):
        nonlocal tx_fee
        now = batch["slot"]
        if tx_fee is None:
            tx_fee = state.tx_fee_lamports()
        orders = []
        cap = state.hello["caps"]["max_orders_per_batch"]
        traded = []  # mints with a trade in this batch, first-seen order
        traded_seen = set()

        for e in batch["events"]:
            kind = e["event"]
            mint = e["mint"]
            if kind == "CreateEvent":
                t = tape_of(mint)
                t.created = e["slot"]
                t.creator = e.get("creator") or e.get("user")
                vq = int(e["virtual_quote_reserves"])
                vt = int(e["virtual_token_reserves"])
                t.create_price = (vq / vt) if vt else 0.0
            elif kind == "TradeEvent":
                t = tape_of(mint)
                sol = int(e["sol_amount"]) / LAMPORTS
                t.last_trade_slot = e["slot"]
                if mint not in traded_seen:
                    traded_seen.add(mint)
                    traded.append(mint)
                if e["is_buy"]:
                    t.buys += 1
                    t.buy_sol += sol
                    user = e["user"]
                    if user != t.creator:
                        prev = t.buyers.get(user, 0.0) + sol
                        t.buyers[user] = prev
                        if prev > t.top_buyer:
                            t.top_buyer = prev
                else:
                    if e["user"] == t.creator:
                        t.creator_sold = True
            # CompleteEvent: the harness force-closes; nothing to do here.

        pending_mints = set()
        for po in state.pending.values():
            pending_mints.add(po.order["mint"])

        # ---- exits first -------------------------------------------------
        for mint in list(held):
            h = held[mint]
            pos = state.positions.get(mint)
            curve = state.curves.get(mint)
            if pos is None:
                if mint not in pending_mints:
                    held.pop(mint)
                    t = tape_of(mint)
                    t.last_exit = now
                continue
            if curve is None or curve.complete:
                continue
            vq = int(curve.virtual_quote_reserves)
            vt = int(curve.virtual_token_reserves)
            tokens = int(pos.token_amount)
            cost = int(pos.cost_lamports)
            value = _sell_proceeds(tokens, vq, vt, tx_fee)
            if value > h.peak:
                h.peak = value
            t = tape_of(mint)
            if t.last_trade_slot > h.last_trade_slot:
                h.last_trade_slot = t.last_trade_slot

            exit_all = False
            if value < cost * p.hard_stop:
                exit_all = True
            elif h.peak >= cost * p.trail_arm and value < h.peak * p.trail:
                exit_all = True
            elif now - h.opened > p.max_hold:
                exit_all = True
            elif t.creator_sold:
                exit_all = True
            elif now - h.last_trade_slot > p.stale:
                exit_all = True

            if exit_all:
                if mint in pending_mints or len(orders) >= cap:
                    continue
                orders.append({"side": "sell", "mint": mint,
                               "token_amount": tokens,
                               "max_slippage_bps": 10_000})
                pending_mints.add(mint)
            elif not h.took_half and value >= cost * p.tp_half_at:
                if mint in pending_mints or len(orders) >= cap:
                    continue
                half = tokens // 2
                if half > 0:
                    orders.append({"side": "sell", "mint": mint,
                                   "token_amount": half,
                                   "max_slippage_bps": 10_000})
                    h.took_half = True
                    pending_mints.add(mint)

        # ---- entries ------------------------------------------------------
        free = state.free_cash_lamports()
        slots_left = p.max_open - state.committed_position_count()
        new_entries = 0
        for mint in traded:
            if len(orders) >= cap or new_entries >= p.max_new_per_batch:
                break
            if slots_left <= 0:
                break
            if mint in held or mint in pending_mints:
                continue
            if mint in state.positions:
                continue
            curve = state.curves.get(mint)
            if curve is None or curve.complete:
                continue
            t = tapes[mint]
            if t.created is None or now - t.created > p.max_age:
                continue
            if t.entries >= p.max_entries or now - t.last_exit < p.cooldown:
                continue
            if t.creator_sold:
                continue
            if t.buys < p.min_buys_seen:
                continue
            rq = int(curve.real_quote_reserves)
            if rq < p.min_real_sol or rq > p.max_real_sol:
                continue
            if len(t.buyers) > p.max_buyers:
                continue
            if t.buy_sol > 0 and t.top_buyer > p.max_top_share * t.buy_sol:
                continue
            vq = int(curve.virtual_quote_reserves)
            vt = int(curve.virtual_token_reserves)
            if vt <= 0 or t.create_price <= 0:
                continue
            price = vq / vt
            if price > t.create_price * p.max_runup:
                continue
            if price < t.create_price * p.min_runup:
                continue
            cap_sol = state.max_buy_lamports(mint)
            amount = min(p.stake, cap_sol, free - tx_fee)
            if amount < p.min_buy:
                continue
            orders.append({"side": "buy", "mint": mint,
                           "quote_lamports": int(amount),
                           "max_slippage_bps": 10_000})
            free -= int(amount) + tx_fee
            slots_left -= 1
            new_entries += 1
            t.entries += 1
            held[mint] = _Held(now)
            h = held[mint]
            h.last_trade_slot = t.last_trade_slot
        return orders

    return on_batch
