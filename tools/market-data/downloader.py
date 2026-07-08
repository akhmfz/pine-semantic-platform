#!/usr/bin/env python3
# downloader.py — Market Data Downloader Orchestrator
#
# Usage:
#   python downloader.py --provider tradingview --symbols BBCA --bars 20
#   python downloader.py --provider tradingview --market idx80 --bars 500 --export
#   python downloader.py --provider yfinance --market idx80 --bars 500 --export
#
# Environment:
#   TV_USERNAME, TV_PASSWORD  (optional, for tvdatafeed)

import argparse
import sys
import os
import time
from pathlib import Path

# Ensure tools/ is importable
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent / 'scripts'))

from dotenv import load_dotenv


# IDX80+ ticker list (from Papan Gerak sector watchlists)
IDX80_SYMBOLS = [
    # Banks (27)
    'BBCA', 'BBRI', 'BBNI', 'BMRI', 'BNGA', 'BDMN', 'BNLI', 'NISP',
    'MAYA', 'AGRO', 'BJBR', 'BJTM', 'BTPN', 'BSIM', 'SDRA', 'PNBN',
    'BBTN', 'BCIC', 'BKSW', 'BABP', 'BACA', 'BGTG', 'DNAR', 'INPC',
    'NOBU', 'MASB', 'RBMS',
    # Coal (16)
    'ADRO', 'PTBA', 'ITMG', 'BUMI', 'BYAN', 'HRUM', 'MYOH', 'GEMS',
    'INDY', 'ADMR', 'ARII', 'DOID', 'KKGI', 'MITI', 'SMMT', 'TOBA',
    # CPO (15)
    'AALI', 'LSIP', 'SIMP', 'TBLA', 'SSMS', 'DSNG', 'SMAR', 'BISI',
    'MGRO', 'JAWA', 'UNSP', 'GOLL', 'TAPG', 'ANJT', 'PALM',
    # Consumer (20)
    'ICBP', 'UNVR', 'MYOR', 'INDF', 'GGRM', 'HMSP', 'KLBF', 'SIDO',
    'ADES', 'CAMP', 'CLEO', 'COCO', 'DLTA', 'ULTJ', 'ROTI', 'SKLT',
    'STTP', 'TSPC', 'WILM', 'SKBM',
    # Industrial (20)
    'ASII', 'AUTO', 'GJTL', 'MPMX', 'SMSM', 'INDS', 'KBLI', 'KBLM',
    'LION', 'LPIN', 'MASA', 'NIPS', 'PRAS', 'SCBD', 'SRSN', 'SULI',
    'TFCO', 'TRIS', 'UNIT', 'VOKS',
    # Healthcare (15)
    'KLBF', 'SIDO', 'MIKA', 'HEAL', 'KAEF', 'INAF', 'DVLA', 'MERK',
    'TSPC', 'PEHA', 'PRIM', 'PYFA', 'SOHO', 'SCPI', 'IRRA',
    # Property (20)
    'CTRA', 'PWON', 'LPKR', 'SMRA', 'BSDE', 'ADRI', 'ASRI', 'BKSL',
    'BAPA', 'BIPP', 'COWL', 'DUTI', 'ELTY', 'EMDE', 'FORU', 'GAMA',
    'GMTD', 'GPRA', 'JRPT', 'KIJA',
    # Infrastructure (15)
    'JSMR', 'TLKM', 'EXCL', 'ISAT', 'FREN', 'IBST', 'KEEN', 'META',
    'MTEL', 'PBRX', 'TBIG', 'TOWR', 'WIFI', 'WINS', 'ZBRA',
    # Technology (20)
    'GOTO', 'BUKA', 'EMTK', 'MTDL', 'DCII', 'HDIT', 'KREN', 'LUCK',
    'MARI', 'MCAS', 'MLPT', 'MPAY', 'NICE', 'PANI', 'PTDU', 'RATU',
    'SAGE', 'TELE', 'WGSH', 'YELO',
    # Transportation (15)
    'ASSA', 'BIRD', 'SAFE', 'TAXI', 'BPTR', 'CARS', 'CPRT', 'GIAA',
    'HEXA', 'INDX', 'LRNA', 'MIRA', 'SDMU', 'SMDR', 'TAMU',
]

# Deduplicate (some tickers appear in multiple watchlists)
IDX80_SYMBOLS = list(dict.fromkeys(IDX80_SYMBOLS))
IDX80_SYMBOLS.sort()

# Step-wise testing groups
STEP_GROUPS = {
    1: ['BBCA'],
    2: ['BBCA', 'BMRI', 'TLKM', 'ADRO', 'ASII'],
    3: ['BBCA', 'BBRI', 'BBNI', 'BMRI', 'TLKM', 'EXCL', 'ISAT',
        'ADRO', 'PTBA', 'ITMG', 'ASII', 'AALI', 'LSIP', 'ICBP',
        'UNVR', 'KLBF', 'CTRA', 'PWON', 'JSMR', 'GOTO'],
    4: IDX80_SYMBOLS,  # Full
}

BAR_SUGGESTIONS = {
    'test': 20,
    'verify': 100,
    'minimal': 252,
    'standard': 500,
}


def load_env():
    """Load .env file from project root or home directory."""
    env_paths = [
        Path(__file__).resolve().parent / '.env',
        Path.home() / '.env',
    ]
    for p in env_paths:
        if p.exists():
            load_dotenv(p)
            return str(p)
    return None


def main():
    load_env()

    parser = argparse.ArgumentParser(description='Market Data Downloader')
    parser.add_argument('--provider', default='tradingview',
                        choices=['tradingview', 'yfinance'],
                        help='Data provider')
    parser.add_argument('--symbols', nargs='+',
                        help='Specific symbols (space-separated): BBCA BMRI')
    parser.add_argument('--market', choices=['idx80'],
                        help='Predefined market to download')
    parser.add_argument('--step', type=int, choices=[1, 2, 3, 4], default=1,
                        help='Step: 1 (1 sym), 2 (5 sym), 3 (20 sym), 4 (IDX80)')
    parser.add_argument('--bars', type=int, default=20,
                        help='Number of bars per symbol/interval (max 5000)')
    parser.add_argument('--intervals', nargs='+', default=['D', 'W', 'M'],
                        choices=['D', 'W', 'M'],
                        help='Timeframes to download')
    parser.add_argument('--delay', type=float, default=1.0,
                        help='Delay between requests in seconds')
    parser.add_argument('--export', action='store_true',
                        help='Export CSV after download')
    parser.add_argument('--output', type=str,
                        help='Output CSV filename (default: auto)')
    parser.add_argument('--clear-cache', action='store_true',
                        help='Clear cache before downloading')
    parser.add_argument('--no-cache', action='store_true',
                        help='Skip cache read/write')

    args = parser.parse_args()

    # Determine symbols
    if args.symbols:
        symbols = args.symbols
    elif args.market == 'idx80':
        symbols = STEP_GROUPS[args.step]
    else:
        symbols = STEP_GROUPS[args.step]

    print(f"Provider:    {args.provider}")
    print(f"Symbols:     {len(symbols)} ({', '.join(symbols[:5])}{'...' if len(symbols) > 5 else ''})")
    print(f"Intervals:   {', '.join(args.intervals)}")
    print(f"Bars:        {args.bars}")
    print(f"Step:        {args.step}")
    print(f"Export CSV:  {'yes' if args.export else 'no'}")
    print(f"Cache:       {'disabled' if args.no_cache else 'enabled'}")

    # Initialize provider
    if args.provider == 'tradingview':
        from providers.tradingview import TVDatafeedProvider
        provider = TVDatafeedProvider()
    elif args.provider == 'yfinance':
        from providers.tradingview import YFinanceProvider
        provider = YFinanceProvider()
    else:
        raise ValueError(f"Unknown provider: {args.provider}")

    print(f"\nProvider '{provider.name}' initialized."
          f" Credentials: {'✓' if os.getenv('TV_USERNAME') else '⚠ none (limited)'}")

    # Clear cache if requested
    if args.clear_cache:
        from cache import clear_cache
        clear_cache()
        print("\nCache cleared.")

    # Download
    total_calls = len(symbols) * len(args.intervals)
    success = 0
    errors = []

    print(f"\nDownloading {total_calls} symbol×interval combinations...\n")

    for i, symbol in enumerate(symbols):
        for interval in args.intervals:
            # Check cache first
            if not args.no_cache:
                from cache import read_cache
                cached = read_cache(symbol, 'IDX', interval)
                if cached is not None and len(cached) >= args.bars:
                    success += 1
                    continue

            try:
                df = provider.get_hist(
                    symbol=symbol,
                    exchange='IDX',
                    interval=interval,
                    n_bars=args.bars,
                )

                if df is not None and not df.empty:
                    if not args.no_cache:
                        from cache import write_cache
                        write_cache(symbol, 'IDX', interval, df, provider.name)
                    success += 1
                    print(f"  ✓ {symbol} {interval} ({len(df)} bars)")
                else:
                    errors.append(f"{symbol} {interval}: empty response")
                    print(f"  ✗ {symbol} {interval}: empty")

            except Exception as e:
                errors.append(f"{symbol} {interval}: {e}")
                print(f"  ✗ {symbol} {interval}: {e}")

            time.sleep(args.delay)

    # Summary
    print(f"\n{'=' * 50}")
    print(f"  Success: {success}/{total_calls}")
    if errors:
        print(f"  Errors:  {len(errors)}")
        for e in errors[:5]:
            print(f"    - {e}")
        if len(errors) > 5:
            print(f"    ... and {len(errors) - 5} more")

    # Export CSV if requested
    if args.export and success > 0:
        from exporter import export_csv
        csv_path = export_csv(
            symbols=symbols,
            exchange='IDX',
            intervals=args.intervals,
            output_file=args.output,
        )
        print(f"\nCSV ready: {csv_path}")
        print("Run experiment: node tests/e2/run-e1.5.mjs")

    return 0 if not errors else 1


if __name__ == '__main__':
    sys.exit(main())
