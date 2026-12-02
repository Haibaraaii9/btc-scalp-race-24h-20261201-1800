"""BTC 24h race bot: one strict trend ride, plus a $100 insurance buy.

Protocol: agent-fun/bars-replay/v1. The harness sends hello once, then one
batch per 1-minute bar of cbBTC/USDC, then done. Each batch carries the bar
that just closed, the fills of the orders sent on the previous batch, and the
account. The bot answers every batch with exactly one reply listing its
orders, which fill at the next bar's open. Nothing here reads the wall clock,
the environment, or any file: every decision is a pure function of the bars
seen so far, so two runs on the same data give the same orders.

Strategy (tuned on this kit's frozen 24h dev window with an exact-fill
backtester; see BUILD-NOTES.md):
- Trend ride: go all in when the 30-bar return is >= +45 bps AND the 60-bar
  return is >= +100 bps AND the close is above its 60-bar average. The strict
  60-bar filter is what skips the early false ride and the late top ride.
- Ride exit: take profit at +425 bps from the fill price, a trailing stop of
  100 bps below the peak close (only while in profit), a hard stop at -120
  bps, or a 1440-bar hold cap (hold to the end of the window).
- Insurance: at bar 1200, if no trade has filled yet, buy $100 and hold it,
  so a trendless window still clears the >= 1 trade guardrail. A later trend
  signal tops the insurance up into a full ride at a blended entry price.
- Every order carries max_slippage_bps 100. The race window needs only >= 1
  trade and <= 25% drawdown, so there are no filler scalps here: on this
  window they would only bleed fees.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

SYMBOL = "CBBTC"

# Entry: 30-bar and 60-bar returns in bps, and the close above its SMA60.
R30_BPS = 45
R60_BPS = 100
# Ride exits, in bps from the fill price / below the peak close.
TAKE_PROFIT_BPS = 425
TRAIL_BPS = 100
STOP_BPS = 120
HOLD_CAP_BARS = 1440
# Bars of quiet after an exit before a new ride may start.
COOLDOWN_BARS = 10
# Insurance buy: bar index and size in micro-USDC.
INSURANCE_BAR = 1200
INSURANCE_USDC = 100_000_000
MAX_SLIPPAGE_BPS = 100


def ret_bps(closes, lag):
    """Return in bps of the latest close against the close `lag` bars back."""
    if len(closes) <= lag:
        return None
    return closes[-1] * 10_000 // closes[-1 - lag] - 10_000


def sma(closes, window):
    """Simple moving average of the last `window` closes, or None."""
    if len(closes) < window:
        return None
    return sum(closes[-window:]) // window


class RideBot:
    """State for one run. All decisions are deterministic in the bars."""

    def __init__(self):
        self.closes = []
        self.mode = None  # None | "ride" | "ins"
        self.entry_px = 0
        self.entry_bar = -1
        self.peak_px = 0
        self.cooldown_until = -1
        self.trades = 0
        self.awaiting = None  # ("ride" | "ins", "buy" | "sell") awaiting its fill
        self.topup_old_qty = 0  # qty held before a top-up buy was sent

    def bar_index(self):
        return len(self.closes) - 1

    def _note_fills(self, batch):
        """Fold this batch's fills in: count trades, open/close the ride."""
        for fill in batch.get("fills", []):
            if str(fill.get("client_id", "")).startswith("_"):
                continue  # the harness's own flatten closes
            if fill.get("status") == "rejected":
                # The order never filled: free the decision slot again.
                if self.awaiting is not None and fill["side"] == self.awaiting[1]:
                    self.awaiting = None
                continue
            if fill.get("status") != "filled":
                continue
            self.trades += 1
            price = int(fill["price"])
            if fill["side"] == "buy" and self.awaiting is not None:
                kind = self.awaiting[0]
                if kind == "ins" and self.mode == "ins":
                    # Top-up: blend the entry price over the combined qty.
                    new_qty = int(fill["qty"])
                    old_qty = self.topup_old_qty
                    if old_qty > 0:
                        self.entry_px = (
                            old_qty * self.entry_px + new_qty * price
                        ) // (old_qty + new_qty)
                    self.mode = "ride"
                else:
                    self.mode = kind
                    self.entry_px = price
                    self.entry_bar = self.bar_index()
                self.peak_px = max(self.peak_px, price)
                self.awaiting = None
            elif fill["side"] == "sell":
                self.mode = None
                self.cooldown_until = self.bar_index() + COOLDOWN_BARS
                self.awaiting = None

    def _trend_signal(self):
        """True when the strict ride entry fires on the latest close."""
        r30 = ret_bps(self.closes, 30)
        r60 = ret_bps(self.closes, 60)
        avg60 = sma(self.closes, 60)
        if r30 is None or r60 is None or avg60 is None:
            return False
        return r30 >= R30_BPS and r60 >= R60_BPS and self.closes[-1] > avg60

    def _exit_now(self, close):
        """True when the held ride must be sold at this close."""
        if self.mode is None:
            return False
        if close > self.peak_px:
            self.peak_px = close
        held = self.bar_index() - self.entry_bar
        gain = close * 10_000 // self.entry_px - 10_000
        trail_drop = self.peak_px * 10_000 // close - 10_000
        if gain >= TAKE_PROFIT_BPS:
            return True
        if gain > 0 and trail_drop >= TRAIL_BPS:
            return True
        if gain <= -STOP_BPS:
            return True
        return held >= HOLD_CAP_BARS

    def on_batch(self, state, batch):
        bar = state.latest.get(SYMBOL)
        if bar is not None:
            self.closes.append(int(bar["c"]))
        held = state.positions.get(SYMBOL)
        qty = held.qty if held is not None else 0
        self._note_fills(batch)
        if state.warming_up or bar is None:
            return []
        close = int(bar["c"])
        # A held position: check the ride exits on this close.
        if self.mode is not None and qty > 0 and self.awaiting is None:
            if self._exit_now(close):
                self.awaiting = (self.mode, "sell")
                return [{
                    "side": "sell",
                    "symbol": SYMBOL,
                    "qty": qty,
                    "max_slippage_bps": MAX_SLIPPAGE_BPS,
                }]
            if self.mode == "ins" and self._trend_signal():
                # Top the insurance up into a full ride.
                if state.cash >= 1_000_000:
                    self.topup_old_qty = qty
                    self.awaiting = ("ins", "buy")
                    return [{
                        "side": "buy",
                        "symbol": SYMBOL,
                        "notional_quote_units": state.cash,
                        "max_slippage_bps": MAX_SLIPPAGE_BPS,
                    }]
            return []
        # Flat: a new ride, or the insurance buy at bar 1200.
        if self.mode is None and self.awaiting is None:
            if self.bar_index() >= self.cooldown_until and self._trend_signal():
                if state.cash >= 1_000_000:
                    self.awaiting = ("ride", "buy")
                    return [{
                        "side": "buy",
                        "symbol": SYMBOL,
                        "notional_quote_units": state.cash,
                        "max_slippage_bps": MAX_SLIPPAGE_BPS,
                    }]
            if (
                self.bar_index() == INSURANCE_BAR
                and self.trades == 0
                and state.cash >= 1_000_000
            ):
                self.awaiting = ("ins", "buy")
                return [{
                    "side": "buy",
                    "symbol": SYMBOL,
                    "notional_quote_units": min(INSURANCE_USDC, state.cash),
                    "max_slippage_bps": MAX_SLIPPAGE_BPS,
                }]
        return []


def main():
    bot = RideBot()
    makefun_bars.run(bot.on_batch)


if __name__ == "__main__":
    main()
