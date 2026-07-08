# Market Data Downloader

Downloads IDX stock data for E2 real-market validation.

## Setup
```bash
source ../../.venv/bin/activate   # or create your own venv
pip install python-dotenv tvdatafeed-enhanced yfinance pandas pyarrow
```

Optional: copy `.env.example` to `.env` and add TradingView credentials for better rate limits.

## Usage
```bash
# Step 1 — single symbol, test
python downloader.py --symbols BBCA --bars 20

# Step 2 — 5 symbols, all intervals
python downloader.py --step 2 --bars 100 --intervals D W M

# Step 4 — full IDX80 from yfinance (fast, no auth)
python downloader.py --provider yfinance --step 4 --bars 500 --intervals D W M --delay 0.3

# Full IDX80 from TradingView (requires credentials for reliability)
python downloader.py --provider tradingview --step 4 --bars 500 --delay 2.0

# Export cache to CSV
python -c "from exporter import export_csv; from cache import CACHE_DIR; symbols = sorted(set(p.stem.split('_')[1] for p in CACHE_DIR.glob('*_d.parquet'))); export_csv(symbols, output_file='idx80_20260708.csv')"
```

## Architecture
```
providers/
  base.py          — Abstract DataProvider interface
  tradingview.py   — TVDatafeedProvider (tvdatafeed-enhanced)
                   — YFinanceProvider fallback
cache.py           — Parquet local cache with TTL + SHA256 integrity
exporter.py        — Cache → CSV (raw OHLCV + scorer placeholder columns)
downloader.py      — CLI orchestrator with step-wise scaling
```

## Verification stages
1. 1 symbol, 20 bars, Daily     → ✓
2. 5 symbols, 100 bars, D/W/M   → ✓
3. 20 symbols, 500 bars, D/W/M  → ✓ (57/60, 3 WebSocket drops)
4. 168 symbols, ~244 bars, D/W/M → ✓ (502/540, 13 delisted tickers)

## CSV output format
`output/idx80_YYYYMMDD.csv`:
ticker, date, timeframe, baseline_score (empty), mtf_score (empty), trend, momentum, volatility, volume, mtf_direction, mtf_penalty_pct, signal_base, signal_mtf, **open, high, low, close, volume_raw**

## Current dataset
- **Provider**: yfinance (primary bulk), tvdatafeed-enhanced (verification)
- **Symbols**: 168/180 IDX tickers (12 delisted on Yahoo)
- **Date range**: Apr 2026 – Jul 2026 (Daily), ~1 year
- **Total rows**: 65,001 across D/W/M intervals
- **Cache**: Parquet files in `cache/` (24hr TTL)
