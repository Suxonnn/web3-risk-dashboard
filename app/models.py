from datetime import datetime, timezone

from sqlalchemy import DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


def utcnow():
    """Waktu UTC tanpa info zona (SQLite tidak menyimpan zona waktu)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class LiquiditySnapshot(Base):
    __tablename__ = "liquidity_snapshots"

    id: Mapped[int] = mapped_column(primary_key=True)
    symbol: Mapped[str] = mapped_column(String(20), index=True)
    ts: Mapped[datetime] = mapped_column(DateTime, default=utcnow, index=True)
    mid_price: Mapped[float]
    spread_bps: Mapped[float]
    depth_01pct_usd: Mapped[float | None]   # None = buku tidak cukup dalam
    slippage_bps: Mapped[float | None]      # None = buku tidak cukup dalam