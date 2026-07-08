# report.py — JSON + Markdown report generation
import json
from pathlib import Path
from datetime import datetime

OUTPUT_DIR = Path(__file__).resolve().parent / 'output'


def generate_metadata(dataset_path: str, config: dict) -> dict:
    """Generate reproducible dataset metadata block."""
    return {
        'dataset': str(Path(dataset_path).name),
        'provider': config.get('provider', 'yfinance'),
        'symbols': config.get('symbols_count', 0),
        'rows': config.get('rows', 0),
        'timeframes': ['D', 'W', 'M'],
        'generated_at': datetime.now().isoformat(),
        'rfc': 'P1-2',
        'pipeline': 'pine-semantic-platform/tests/e2',
        'params': {
            'weights': {
                'primary': config.get('mtf_primary_weight', 50),
                'secondary': config.get('mtf_secondary_weight', 35),
                'tertiary': config.get('mtf_tertiary_weight', 15),
            },
            'alpha': config.get('mtf_alpha', 0.70),
            'max_penalty': config.get('mtf_max_penalty', 0.25),
            'hysteresis': config.get('mtf_direction_hysteresis', 10.0),
            'baseline_weights': {
                'trend': 30, 'momentum': 30,
                'volatility': 20, 'volume': 20,
            },
        },
    }


def save_json(report: dict, path: str | Path) -> str:
    """Save report as JSON."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, 'w') as f:
        json.dump(report, f, indent=2, default=str)
    return str(path)


def generate_markdown(report: dict, output_dir: str | Path) -> str:
    """Generate rich Markdown report."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / 'e2-report.md'

    meta = report.get('metadata', {})
    params = meta.get('params', {})

    lines = []
    lines.append('# Sprint E2 — Real Market Validation Report\n')
    lines.append(f'**Generated**: {meta.get("generated_at", "unknown")}')
    lines.append(f'**Dataset**: {meta.get("dataset", "N/A")}')
    lines.append(f'**Symbols**: {meta.get("symbols", 0)}  |  **Rows**: {meta.get("rows", 0):,}')
    lines.append(f'**Provider**: {meta.get("provider", "N/A")}')
    lines.append(f'**RFC**: {meta.get("rfc", "N/A")}')
    lines.append('')

    # Parameters
    lines.append('## Parameters (Frozen)\n')
    lines.append(f'| Parameter | Value |')
    lines.append(f'|---|---|')
    lines.append(f'| Primary/Secondary/Tertiary | {params.get("weights", {}).get("primary", 50)}/{params.get("weights", {}).get("secondary", 35)}/{params.get("weights", {}).get("tertiary", 15)} |')
    lines.append(f'| α (blend) | {params.get("alpha", 0.70)} |')
    lines.append(f'| Max Penalty | {params.get("max_penalty", 0.25)} |')
    lines.append(f'| Hysteresis | {params.get("hysteresis", 10.0)} |')
    lines.append(f'| Baseline (T/M/V/Vo) | {params.get("baseline_weights", {}).get("trend", 30)}/{params.get("baseline_weights", {}).get("momentum", 30)}/{params.get("baseline_weights", {}).get("volatility", 20)}/{params.get("baseline_weights", {}).get("volume", 20)} |')
    lines.append('')

    # Validation
    val = report.get('validation', {})
    if val:
        lines.append('## Dataset Validation\n')
        lines.append(f'- **Status**: {"✅ VALID" if val.get("valid") else "❌ INVALID"}')
        lines.append(f'- **Total Rows**: {val.get("total_rows", 0):,}')
        lines.append(f'- **Unique Tickers**: {len(val.get("unique_tickers", []))}')
        lines.append(f'- **Date Range**: {val.get("date_range", {}).get("min", "N/A")} → {val.get("date_range", {}).get("max", "N/A")}')
        if val.get('errors'):
            lines.append(f'- **Errors**: {len(val["errors"])}')
            for e in val['errors'][:5]:
                lines.append(f'  - ✗ {e}')
        if val.get('warnings'):
            lines.append(f'- **Warnings**: {len(val["warnings"])}')
        lines.append('')

    # Validation stats
    scoring = report.get('scoring', {})
    if scoring:
        lines.append('## Scoring Summary\n')
        lines.append(f'| Metric | Baseline | MTF | Δ |')
        lines.append(f'|---|---|---|---|')
        bs = scoring.get('baseline_stats', {})
        ms = scoring.get('mtf_stats', {})
        for k in ['mean', 'median', 'std', 'min', 'max']:
            bv = bs.get(k, 'N/A')
            mv = ms.get(k, 'N/A')
            dv = ''
            if isinstance(bv, (int, float)) and isinstance(mv, (int, float)) and bv != 0:
                dv = f'{((mv - bv) / bv * 100):+.1f}%'
            lines.append(f'| {k.capitalize()} | {bv} | {mv} | {dv} |')
        lines.append('')

    # Statistical significance
    stats = report.get('stats', {})
    if stats:
        lines.append('## Statistical Significance\n')
        for test_name, test_result in stats.items():
            if isinstance(test_result, dict) and 'error' not in test_result:
                lines.append(f'### {test_name.replace("_", " ").title()}\n')
                lines.append(f'| Metric | Value |')
                lines.append(f'|---|---|')
                for k, v in test_result.items():
                    if isinstance(v, dict):
                        nested = ' | '.join(f'{sk}: {sv}' for sk, sv in v.items())
                        lines.append(f'| {k} | {nested} |')
                    else:
                        lines.append(f'| {k} | {v} |')
                lines.append('')

    # KPIs
    kpis = report.get('kpis', {})
    if kpis:
        lines.append('## Key Performance Indicators\n')
        for kpi_name, kpi_data in kpis.items():
            lines.append(f'### {kpi_name.replace("_", " ").title()}\n')
            lines.append(f'**{kpi_data.get("description", "")}**\n')
            lines.append('```json')
            lines.append(json.dumps(kpi_data, indent=2, default=str))
            lines.append('```\n')

    # Charts
    charts = report.get('charts', [])
    if charts:
        lines.append('## Charts\n')
        for c in charts:
            rel = Path(c).name
            lines.append(f'![{rel}](charts/{rel})\n')

    # Metadata
    lines.append('---\n')
    lines.append('*Report generated by pine-semantic-platform/tests/e2*')

    with open(path, 'w') as f:
        f.write('\n'.join(lines))

    return str(path)
