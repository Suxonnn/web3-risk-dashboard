import numpy as np
import pandas as pd

from app.risk.liquidity import estimate_slippage_bps
from app.risk.market import TRADING_DAYS, get_close_prices
from app.services.binance_client import get_order_book, get_price


def portfolio_risk(holdings, days=365, level=0.95):
    """holdings: jumlah koin per simbol, misalnya {"BTCUSDT": 0.05, "ETHUSDT": 1.0}."""
    symbols = [s for s, q in holdings.items() if q > 0]
    if not symbols:
        raise ValueError("Portofolio kosong")

    live = {s: get_price(s) for s in symbols}
    values = pd.Series({s: holdings[s] * live[s] for s in symbols})
    total = float(values.sum())
    w = values / total

    # Return sederhana (bukan log) karena return portofolio adalah jumlah tertimbang
    # dari return sederhana tiap aset. Bobot dianggap konstan di seluruh periode.
    prices = get_close_prices(symbols, days=days)
    rets = prices.pct_change().dropna()[symbols]
    rp = rets.dot(w[symbols])

    cov = (rets.cov() * TRADING_DAYS).loc[symbols, symbols].values
    wv = w[symbols].values
    port_var = float(wv @ cov @ wv)
    port_vol = float(np.sqrt(port_var))
    asset_vol = np.sqrt(np.diag(cov))
    div_ratio = float((wv * asset_vol).sum() / port_vol)
    contrib = wv * (cov @ wv) / port_var          # jumlahnya 1

    cutoff = rp.quantile(1 - level)
    var = float(-cutoff)
    cvar = float(-rp[rp <= cutoff].mean())
    cum = (1 + rp).cumprod()
    mdd = float((cum / cum.cummax() - 1).min())

    hhi = float((wv ** 2).sum())

    assets = {}
    for i, s in enumerate(symbols):
        bids, asks = get_order_book(s, limit=1000)
        mid = (float(bids[0][0]) + float(asks[0][0])) / 2
        slip = estimate_slippage_bps(bids, mid, float(values[s]))   # jual ke sisi bid
        assets[s] = {
            "quantity": holdings[s],
            "price": live[s],
            "value_usd": float(values[s]),
            "weight": float(wv[i]),
            "risk_contribution": float(contrib[i]),
            # None = posisi lebih besar dari 1000 level order book yang terlihat
            "liquidation_slippage_bps": None if slip is None else abs(float(slip)),
        }

    return {
        "total_usd": total,
        "assets": assets,
        "hhi": hhi,
        "effective_n": 1 / hhi,
        "volatility_annual": port_vol,
        "diversification_ratio": div_ratio,
        "var95_1d": var,
        "var95_1d_usd": var * total,
        "cvar95_1d": cvar,
        "cvar95_1d_usd": cvar * total,
        "max_drawdown": mdd,
    }


if __name__ == "__main__":
    import json
    demo = {"BTCUSDT": 0.05, "ETHUSDT": 1.0, "BNBUSDT": 5.0}
    print(json.dumps(portfolio_risk(demo), indent=2))