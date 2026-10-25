import numpy as np
import pandas as pd

from app.services.binance_client import get_klines

TRADING_DAYS = 365   # kripto diperdagangkan 24/7


def get_close_prices(symbols, interval="1d", days=365) -> pd.DataFrame:
    """Harga penutupan harian; candle terakhir (belum selesai) dibuang."""
    closes = {}
    for s in symbols:
        df = get_klines(s, interval=interval, limit=days + 1)
        df = df.iloc[:-1]
        closes[s] = df.set_index("open_time")["close"]
    return pd.DataFrame(closes)


def log_returns(prices: pd.DataFrame) -> pd.DataFrame:
    return np.log(prices / prices.shift(1)).dropna()


def annual_volatility(returns, trading_days=TRADING_DAYS):
    return returns.std() * np.sqrt(trading_days)


def max_drawdown(prices):
    """Mengembalikan (max drawdown, seri drawdown). Nilai negatif."""
    drawdown = prices / prices.cummax() - 1
    return drawdown.min(), drawdown


def hist_var(returns, level=0.95):
    return -returns.quantile(1 - level)


def hist_cvar(returns, level=0.95):
    cutoff = returns.quantile(1 - level)
    return -returns[returns <= cutoff].mean()


def market_risk_table(symbols) -> pd.DataFrame:
    prices = get_close_prices(symbols)
    r = log_returns(prices)
    mdd, _ = max_drawdown(prices)
    return pd.DataFrame({
        "vol_annual_pct": annual_volatility(r) * 100,
        "max_drawdown_pct": mdd * 100,
        "var95_pct": hist_var(r) * 100,
        "cvar95_pct": hist_cvar(r) * 100,
    })


if __name__ == "__main__":
    print(market_risk_table(["BTCUSDT", "ETHUSDT", "BNBUSDT"]).round(2))