# exporter.py — Convert cached Parquet data to experiment-ready CSV
import json
import hashlib
import pandas as pd
from pathlib import Path
from datetime import datetime

TOOLS_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = TOOLS_DIR / 'output'
CACHE_DIR = TOOLS_DIR / 'cache'


def export_csv(symbols: list[str], exchange: str = 'IDX',
               intervals: list[str] | None = None,
               output_file: str | None = None,
               include_components: bool = False) -> str:
    """Export cached data to CSV compatible with tests/e2/importer.mjs.
    
    The CSV format matches tests/e2/templates/idx80-export.csv:
      ticker,date,timeframe,baseline_score,mtf_score,trend,momentum,volatility,volume,mtf_direction,mtf_penalty_pct,signal_base,signal_mtf
    
    Since this is raw OHLCV data (not scored data), baseline_score and mtf_score
    will be computed later by the E2 experiment pipeline. For now, we export
    the raw structure with placeholder score columns.
    
    Returns: path to generated CSV file.
    """

    if intervals is None:
        intervals = ['D', 'W', 'M']

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    rows = []
    # Detect provider from the first cache file's metadata
    provider = 'tvdatafeed'
    meta_files = list(CACHE_DIR.glob('*.meta.json'))
    if meta_files:
        import json as _json
        try:
            with open(meta_files[0]) as _f:
                _m = _json.load(_f)
                provider = _m.get('provider', provider)
        except Exception:
            pass

    metadata = {
        'provider': provider,
        'exported_at': datetime.now().isoformat(),
        'symbols_count': len(symbols),
        'symbols': symbols,
        'exchange': exchange,
        'intervals': intervals,
        'source': 'parquet_cache',
        'sha256': None,
    }

    for symbol in symbols:
        for interval in intervals:
            cache_file = CACHE_DIR / f"{exchange}_{symbol}_{interval.lower()}.parquet"
            if not cache_file.exists():
                cache_file = CACHE_DIR / f"{exchange.lower()}_{symbol.lower()}_{interval.lower()}.parquet"
            if not cache_file.exists():
                continue

            df = pd.read_parquet(cache_file)
            for _, bar in df.iterrows():
                row = {
                    'ticker': symbol,
                    'date': str(bar['datetime'])[:10],
                    'timeframe': interval,
                    'baseline_score': '',
                    'mtf_score': '',
                    'trend': '',
                    'momentum': '',
                    'volatility': '',
                    'volume': '',
                    'mtf_direction': '',
                    'mtf_penalty_pct': '',
                    'signal_base': '',
                    'signal_mtf': '',
                    # Raw OHLCV columns for E2 scoring
                    'open': bar.get('open', ''),
                    'high': bar.get('high', ''),
                    'low': bar.get('low', ''),
                    'close': bar.get('close', ''),
                    'volume_raw': bar.get('volume', ''),
                }
                rows.append(row)

    if not rows:
        raise RuntimeError("No cached data found. Run downloader first.")

    df_out = pd.DataFrame(rows)
    df_out = df_out.sort_values(['ticker', 'date', 'timeframe']).reset_index(drop=True)

    content = df_out.to_json(orient='records', date_format='iso')
    sha = hashlib.sha256(content.encode()).hexdigest()
    metadata['sha256'] = sha
    metadata['rows'] = len(df_out)

    if output_file is None:
        output_file = f"idx80_{datetime.now().strftime('%Y%m%d')}.csv"

    output_path = OUTPUT_DIR / output_file
    df_out.to_csv(output_path, index=False)

    # Save metadata alongside
    meta_path = output_path.with_suffix('.meta.json')
    with open(meta_path, 'w') as f:
        json.dump(metadata, f, indent=2)

    print(f"  Exported: {output_path} ({len(df_out)} rows, {len(symbols)} symbols)")
    print(f"  Metadata: {meta_path}")
    print(f"  SHA256:   {sha}")

    return str(output_path)
