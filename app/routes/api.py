from datetime import timedelta

import requests
from flask import Blueprint, jsonify, request
from sqlalchemy import select

from app.config import SYMBOLS
from app.db import SessionLocal
from app.models import LiquiditySnapshot, utcnow
from app.risk.liquidity import liquidity_snapshot
from app.risk.market import market_risk_table
from app.risk.scoring import risk_score_table
from app.services.binance_client import get_price
from app.services.cache import cached

api_bp = Blueprint("api", __name__)


def _binance_error(e):
    return jsonify(error="Gagal mengambil data dari Binance", detail=str(e)), 502


@api_bp.get("/health")
def health():
    return jsonify(status="ok")


@api_bp.get("/prices")
def prices():
    try:
        data = cached("prices", 5, lambda: {s: get_price(s) for s in SYMBOLS})
    except requests.RequestException as e:
        return _binance_error(e)
    return jsonify(data)


@api_bp.get("/liquidity/<symbol>")
def liquidity(symbol):
    symbol = symbol.upper()
    if symbol not in SYMBOLS:
        return jsonify(error=f"Simbol tidak didukung: {symbol}", supported=SYMBOLS), 404
    try:
        snap = cached(f"liq:{symbol}", 10, lambda: liquidity_snapshot(symbol))
    except requests.RequestException as e:
        return _binance_error(e)
    return jsonify(symbol=symbol, **snap)


@api_bp.get("/market-risk")
def market_risk():
    try:
        table = cached("market", 600, lambda: market_risk_table(SYMBOLS).round(2))
    except requests.RequestException as e:
        return _binance_error(e)
    return jsonify(table.to_dict(orient="index"))


@api_bp.get("/risk")
def risk():
    try:
        table = cached("risk", 120, lambda: risk_score_table(SYMBOLS))
    except requests.RequestException as e:
        return _binance_error(e)
    result = {
        sym: {k: (v if k == "level" else round(float(v), 1)) for k, v in row.items()}
        for sym, row in table.iterrows()
    }
    return jsonify(result)


@api_bp.get("/history/<symbol>")
def history(symbol):
    symbol = symbol.upper()
    if symbol not in SYMBOLS:
        return jsonify(error=f"Simbol tidak didukung: {symbol}", supported=SYMBOLS), 404

    minutes = request.args.get("minutes", 60, type=int)
    minutes = max(1, min(minutes, 1440))   # batasi 1 menit sampai 24 jam
    since = utcnow() - timedelta(minutes=minutes)

    with SessionLocal() as session:
        rows = session.scalars(
            select(LiquiditySnapshot)
            .where(LiquiditySnapshot.symbol == symbol, LiquiditySnapshot.ts >= since)
            .order_by(LiquiditySnapshot.ts)
        ).all()

    points = [
        {
            "ts": r.ts.isoformat() + "Z",
            "mid_price": r.mid_price,
            "spread_bps": r.spread_bps,
            "depth_01pct_usd": r.depth_01pct_usd,
            "slippage_bps": r.slippage_bps,
        }
        for r in rows
    ]
    return jsonify(symbol=symbol, minutes=minutes, count=len(points), points=points)