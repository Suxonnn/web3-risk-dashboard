from datetime import timedelta

import numpy as np
from sqlalchemy import select

from app.db import SessionLocal
from app.models import LiquiditySnapshot, utcnow


def recent_liquidity_median(symbol, minutes=15, min_samples=5):
    """Median depth dan slippage dari snapshot di database dalam N menit terakhir.
    Mengembalikan None jika sampelnya belum cukup."""
    since = utcnow() - timedelta(minutes=minutes)
    with SessionLocal() as session:
        rows = session.scalars(
            select(LiquiditySnapshot)
            .where(LiquiditySnapshot.symbol == symbol, LiquiditySnapshot.ts >= since)
        ).all()
    if len(rows) < min_samples:
        return None

    def med(values):
        values = [v for v in values if v is not None]
        return float(np.median(values)) if values else None

    return {
        "depth_01pct_usd": med([r.depth_01pct_usd for r in rows]),
        "slippage_bps": med([r.slippage_bps for r in rows]),
    }