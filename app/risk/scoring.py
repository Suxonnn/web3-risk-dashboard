import numpy as np
import pandas as pd

from app.risk.market import market_risk_table
from app.risk.liquidity import liquidity_snapshot_median
from app.services.history import recent_liquidity_median


# (nilai_aman, nilai_berisiko) -> skor 0 dan 100. Asumsi awal, silakan sesuaikan.
THRESHOLDS = {
    "vol": (20, 100),            # volatilitas tahunan, %
    "mdd": (10, 80),             # max drawdown (absolut), %
    "cvar": (1, 10),             # CVaR 95% 1 hari, %
    "slippage": (0, 5),          # bps untuk order $100k
    "depth": (7, 5),             # log10(USD): 7 = $10 juta, 5 = $100 ribu
}
WEIGHTS = {"vol": 0.2, "mdd": 0.2, "cvar": 0.2, "slippage": 0.2, "depth": 0.2}


def scale(value, safe, risky):
    """Petakan nilai ke 0-100 secara linear dan batasi di rentang itu.
    Nilai kosong dianggap paling berisiko (100)."""
    if value is None or np.isnan(value):
        return 100.0
    return float(np.clip((value - safe) / (risky - safe) * 100, 0, 100))


def risk_label(score):
    if score < 33:
        return "Rendah"
    if score < 66:
        return "Sedang"
    return "Tinggi"


def risk_score_table(symbols) -> pd.DataFrame:
    market = market_risk_table(symbols)
    rows = {}
    for s in symbols:
        liq = recent_liquidity_median(s, minutes=60) or liquidity_snapshot_median(s)
        m = market.loc[s]
        depth = liq["depth_01pct_usd"]
        log_depth = np.log10(depth) if depth and depth > 0 else None

        parts = {
            "vol": scale(m["vol_annual_pct"], *THRESHOLDS["vol"]),
            "mdd": scale(abs(m["max_drawdown_pct"]), *THRESHOLDS["mdd"]),
            "cvar": scale(m["cvar95_pct"], *THRESHOLDS["cvar"]),
            "slippage": scale(liq["slippage_bps"], *THRESHOLDS["slippage"]),
            "depth": scale(log_depth, *THRESHOLDS["depth"]),
        }
        total = sum(parts[k] * WEIGHTS[k] for k in WEIGHTS)
        rows[s] = {**parts, "skor": total, "level": risk_label(total)}
    return pd.DataFrame(rows).T


if __name__ == "__main__":
    out = risk_score_table(["BTCUSDT", "ETHUSDT", "BNBUSDT"])
    num_cols = ["vol", "mdd", "cvar", "slippage", "depth", "skor"]
    out[num_cols] = out[num_cols].astype(float).round(1)
    print(out.to_string())