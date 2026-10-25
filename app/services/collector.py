import logging

import requests
from sqlalchemy import select

from app.config import SYMBOLS
from app.db import SessionLocal, init_db
from app.models import LiquiditySnapshot
from app.risk.liquidity import depth_within_pct, estimate_slippage_bps
from app.services.binance_client import calc_spread, get_order_book

log = logging.getLogger(__name__)


def collect_liquidity(symbols=SYMBOLS, notional_usd=100_000):
    """Ambil satu snapshot likuiditas per simbol dan simpan ke database.
    Simbol yang gagal diambil dilewati. Mengembalikan jumlah baris tersimpan."""
    rows = []
    for symbol in symbols:
        try:
            bids, asks = get_order_book(symbol, limit=1000)
        except requests.RequestException as e:
            log.warning("Gagal mengambil order book %s: %s", symbol, e)
            continue

        best_bid, best_ask, _, spread_bps = calc_spread(bids, asks)
        mid = (best_bid + best_ask) / 2
        b = depth_within_pct(bids, mid, 0.1, "bid")
        a = depth_within_pct(asks, mid, 0.1, "ask")
        depth = b + a if (b is not None and a is not None) else None

        rows.append(LiquiditySnapshot(
            symbol=symbol,
            mid_price=mid,
            spread_bps=spread_bps,
            depth_01pct_usd=depth,
            slippage_bps=estimate_slippage_bps(asks, mid, notional_usd),
        ))

    with SessionLocal() as session:
        session.add_all(rows)
        session.commit()
    return len(rows)


if __name__ == "__main__":
    init_db()
    n = collect_liquidity()
    print(f"Tersimpan {n} snapshot\n")

    with SessionLocal() as session:
        latest = session.scalars(
            select(LiquiditySnapshot).order_by(LiquiditySnapshot.id.desc()).limit(6)
        )
        for r in latest:
            print(r.ts, r.symbol, f"mid={r.mid_price:.2f}",
                  f"spread={r.spread_bps:.4f}bps",
                  f"depth={r.depth_01pct_usd}", f"slip={r.slippage_bps}")