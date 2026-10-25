import requests
from flask import Blueprint, jsonify

from app.services.binance_client import get_price

api_bp = Blueprint("api", __name__)

SYMBOLS = ["BTCUSDT", "ETHUSDT", "BNBUSDT"]


@api_bp.get("/health")
def health():
    return jsonify(status="ok")


@api_bp.get("/prices")
def prices():
    try:
        data = {s: get_price(s) for s in SYMBOLS}
    except requests.RequestException as e:
        return jsonify(error="Gagal mengambil data dari Binance", detail=str(e)), 502
    return jsonify(data)