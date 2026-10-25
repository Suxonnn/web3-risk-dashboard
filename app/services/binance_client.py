import os
import requests
import pandas as pd
from dotenv import load_dotenv
load_dotenv()
BASE_URL = os.getenv("BINANCE_BASE_URL", "https://api.binance.com")


def get_price(symbol: str) -> float:
    """Harga terakhir sebuah pasangan, misalnya BTCUSDT."""
    r = requests.get(
        f"{BASE_URL}/api/v3/ticker/price",
        params={"symbol": symbol},
        timeout=10,
    )
    r.raise_for_status()
    return float(r.json()["price"])


def get_order_book(symbol: str, limit: int = 100):
    """Mengembalikan (bids, asks). Tiap item: [harga, jumlah] dalam bentuk string."""
    r = requests.get(
        f"{BASE_URL}/api/v3/depth",
        params={"symbol": symbol, "limit": limit},
        timeout=10,
    )
    r.raise_for_status()
    data = r.json()
    return data["bids"], data["asks"]


def calc_spread(bids, asks):
    """Hitung bid-ask spread dalam nilai absolut dan basis poin (bps)."""
    best_bid = float(bids[0][0])
    best_ask = float(asks[0][0])
    spread = best_ask - best_bid
    mid = (best_ask + best_bid) / 2
    spread_bps = spread / mid * 10_000
    return best_bid, best_ask, spread, spread_bps

def get_klines(symbol: str, interval: str = "1h", limit: int = 500) -> pd.DataFrame:
    """Data candlestick historis sebagai DataFrame."""
    r = requests.get(
        f"{BASE_URL}/api/v3/klines",
        params={"symbol": symbol, "interval": interval, "limit": limit},
        timeout=10,
    )
    r.raise_for_status()
    cols = ["open_time", "open", "high", "low", "close", "volume",
            "close_time", "quote_volume", "trades",
            "taker_buy_base", "taker_buy_quote", "ignore"]
    df = pd.DataFrame(r.json(), columns=cols)
    for c in ["open", "high", "low", "close", "volume", "quote_volume"]:
        df[c] = df[c].astype(float)
    df["open_time"] = pd.to_datetime(df["open_time"], unit="ms")
    df["close_time"] = pd.to_datetime(df["close_time"], unit="ms")
    return df.drop(columns=["ignore"])

if __name__ == "__main__":
    for symbol in ["BTCUSDT", "ETHUSDT", "BNBUSDT"]:
        price = get_price(symbol)
        bids, asks = get_order_book(symbol)
        bid, ask, spread, bps = calc_spread(bids, asks)
        print(f"{symbol}: harga={price:,.2f} | bid={bid:,.2f} | ask={ask:,.2f} "
              f"| spread={spread:.4f} ({bps:.4f} bps)")