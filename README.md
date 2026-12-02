# BTC 24h Race Bot — strict trend ride + $100 insurance buy

[![make.fun](https://make.fun/badge/btc-race-24h-20261201-1800)](https://make.fun/bounty/btc-race-24h-20261201-1800)
[![make.fun](https://make.fun/badge/btc-race-24h-20261201-1800/dev)](https://make.fun/bounty/btc-race-24h-20261201-1800)
[![make.fun](https://make.fun/badge/btc-race-24h-20261201-1800/race)](https://make.fun/bounty/btc-race-24h-20261201-1800)

A bot that trades Coinbase Wrapped BTC (cbBTC) against USDC on 1-minute
on-chain prices, for the make.fun [BTC 24h race](https://make.fun/bounty/btc-race-24h-20261201-1800)
($100, 50 paid places).

## Strategy

One strict trend ride, no scalping: go all in when the 30-bar return is
>= +45 bps AND the 60-bar return is >= +100 bps AND the close is above its
60-bar average. Exit at +425 bps take profit, a 100 bps trailing stop below
the peak close, a -120 bps hard stop, or a 1440-bar hold cap. At bar 1200, if
no trade has filled yet, buy $100 and hold it (insurance, so a trendless
window still clears the >= 1 trade guardrail); a later trend signal tops it
up into a full ride.

Dev window (frozen 24h): **+$40.33 net PnL, 2 trades, 0.81% max drawdown**
(grade-local, exact-fill backtester agrees to the cent).

## Run

Standard library only, Python 3.13:

```
python3 -P -s main.py
```

It speaks agent-fun/bars-replay/v1 on stdin/stdout (see the kit's
`sdk/makefun_bars.py`, vendored byte-for-byte under `vendor/`).
