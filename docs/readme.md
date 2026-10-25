# Web3 Risk Dashboard

Dashboard untuk memantau harga dan risiko likuiditas aset kripto (BTC, ETH, BNB) secara berkala, memakai data pasar publik Binance.

![Dashboard](docs/dashboard.png)

## Fitur
- Skor risiko gabungan 0-100 dari 5 metrik: volatilitas, max drawdown, CVaR, slippage, dan depth order book
- Pengumpulan snapshot likuiditas tiap menit ke SQLite (APScheduler)
- Skor likuiditas memakai median snapshot terbaru supaya tidak berisik
- REST API (Flask) dan dashboard dengan Chart.js

## Menjalankan
```bash
pip install -r requirements.txt
cp .env.example .env
python run.py
```
Buka http://127.0.0.1:5000

## Endpoint
`/api/health`, `/api/prices`, `/api/liquidity/<symbol>`, `/api/market-risk`, `/api/risk`, `/api/history/<symbol>`

## Catatan
- Batas skor di `app/risk/scoring.py` adalah asumsi awal, bukan standar baku.
- Bukan nasihat investasi.