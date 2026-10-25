from app.services.binance_client import get_order_book
import time
import numpy as np  

def depth_within_pct(levels, mid, pct, side):
    """Total nilai (USD) order dalam rentang pct% dari harga tengah.
    Mengembalikan None jika order book tidak cukup jauh untuk menutup rentang itu."""
    farthest = float(levels[-1][0])
    covered_pct = abs(farthest - mid) / mid * 100
    if covered_pct < pct:
        return None

    total = 0.0
    for price, qty in levels:
        price, qty = float(price), float(qty)
        if side == "bid" and price >= mid * (1 - pct / 100):
            total += price * qty
        elif side == "ask" and price <= mid * (1 + pct / 100):
            total += price * qty
    return total


def estimate_slippage_bps(asks, mid, notional_usd):
    """Simulasi market buy senilai notional_usd; hasilnya selisih harga rata-rata vs mid (bps).
    Mengembalikan None jika order book tidak cukup dalam."""
    remaining = notional_usd
    cost, qty_bought = 0.0, 0.0
    for price, qty in asks:
        price, qty = float(price), float(qty)
        take_usd = min(remaining, price * qty)
        cost += take_usd
        qty_bought += take_usd / price
        remaining -= take_usd
        if remaining <= 0:
            break
    if remaining > 0:
        return None
    avg_price = cost / qty_bought
    return (avg_price - mid) / mid * 10_000

def liquidity_snapshot(symbol, limit=1000, notional_usd=100_000):
    """Depth ±0,1% (USD) dan slippage (bps) untuk satu simbol. Nilai None = data tidak cukup."""
    bids, asks = get_order_book(symbol, limit=limit)
    mid = (float(bids[0][0]) + float(asks[0][0])) / 2
    b = depth_within_pct(bids, mid, 0.1, "bid")
    a = depth_within_pct(asks, mid, 0.1, "ask")
    depth = b + a if (b is not None and a is not None) else None
    slip = estimate_slippage_bps(asks, mid, notional_usd)
    return {"depth_01pct_usd": depth, "slippage_bps": slip}

def liquidity_snapshot_median(symbol, samples=5, pause=1.0):
    """Median dari beberapa snapshot supaya tidak terpengaruh lonjakan sesaat."""
    depths, slips = [], []
    for i in range(samples):
        snap = liquidity_snapshot(symbol)
        depths.append(snap["depth_01pct_usd"])
        slips.append(snap["slippage_bps"])
        if i < samples - 1:
            time.sleep(pause)

    def med(values):
        arr = np.array([np.nan if v is None else v for v in values], dtype=float)
        if np.all(np.isnan(arr)):
            return None
        return float(np.nanmedian(arr))

    return {"depth_01pct_usd": med(depths), "slippage_bps": med(slips)}

if __name__ == "__main__":
    for symbol in ["BTCUSDT", "ETHUSDT", "BNBUSDT"]:
        bids, asks = get_order_book(symbol, limit=1000)
        mid = (float(bids[0][0]) + float(asks[0][0])) / 2

        parts = []
        for pct in (0.1, 0.5, 1.0):
            b = depth_within_pct(bids, mid, pct, "bid")
            a = depth_within_pct(asks, mid, pct, "ask")
            if b is None or a is None:
                parts.append(f"±{pct}%: n/a")
            else:
                parts.append(f"±{pct}%: ${b + a:,.0f}")

        slip = estimate_slippage_bps(asks, mid, 100_000)
        slip_txt = f"{slip:.2f} bps" if slip is not None else "buku tidak cukup dalam"
        print(f"{symbol}: depth {' | '.join(parts)} | slippage $100k = {slip_txt}")