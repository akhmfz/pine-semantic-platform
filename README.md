# Pine Semantic Platform — Developer Platform for Pine Script

![Version](https://img.shields.io/badge/version-2.0.0-blue)
![Schema](https://img.shields.io/badge/schema-1.1-green)
![API](https://img.shields.io/badge/api-stable-brightgreen)
![Status](https://img.shields.io/badge/status-production--ready-success)
![License](https://img.shields.io/badge/license-MIT-yellow)

Toolchain untuk pengembangan Pine Script — AST parsing, semantic queries, context assembly, validation engine, dan experiment framework.

## Quick Start

```bash
# Install from source
pip install -e .

# Or install from PyPI (future)
# pip install pine-semantic-platform

# Now CLI is available globally:
pine-extract --project-dir /path/to/my-project
pine-query search "score" --format table
pine-context "explain the scoring function" --profile review
pine-validate --workspace /path/to/my-project
```

Or without installation (via Python module):

```bash
python -m scripts.pine_query search "score"
python -m scripts.extract_ast --project-dir /path/to/my-project
```

## CLI Reference (v2.0)

| Command | Entry Point | Description |
|---------|------------|-------------|
| `pine-extract` | `extract_ast.py` | Parse `.pine` files → `pine_semantic.json` |
| `pine-query` | `pine_query.py` | Query engine: search, context, stats, function, variable, module, impact, callers, callees, builtin, explain |
| `pine-context` | `pine_context.py` | Assemble context for LLM prompts with token budget |
| `pine-validate` | `pine_validate.py` | Validation pipeline (parser, schema, graph, golden, context) |
| `pine-inject-graph` | `inject_graph.py` | Inject AST edges into Graphify knowledge graph |
| `pine-validate-semantic` | `validate_semantic.py` | Validate `pine_semantic.json` schema |
| `pine-vault-fix` | `vault-fix.py` | Fix Graphify Obsidian export artifacts |

## Dependencies

- Python 3.10+
- Node.js 18+ (for PineTS-based tests)
- `pynescript` — Pine Script ANTLR parser
- `pinets` — Pine Script runtime (npm)

## Compatibility Matrix

| pine-semantic-platform | papan-instrumen | papan-gerak |
|----------------------|-----------------|-------------|
| v2.0.x               | v1.2+           | v1.2+       |

## Project Structure

```
pine-semantic-platform/
├── scripts/
│   ├── __init__.py
│   ├── _version.py            ← Programmatic version
│   ├── pine_query.py          ← CLI: query engine
│   ├── pine_context.py        ← CLI: context assembly
│   ├── pine_validate.py       ← CLI: validation pipeline
│   ├── extract_ast.py         ← AST parser
│   ├── inject_graph.py        ← Graph injector
│   ├── validate_semantic.py   ← Schema validator
│   ├── vault-fix.py           ← Obsidian export fixer
│   ├── gh-sync.sh             ← GitHub Issues sync
│   ├── lint.sh                ← Pine Script linter
│   ├── release.sh             ← Deterministic release pipeline
│   └── pine_query/            ← Python package (database, builtins, queries, context, validation)
├── tests/
│   ├── run_golden.py          ← Golden test runner
│   ├── golden/                ← Golden snapshots (pi, pg)
│   ├── production/            ← Production validation
│   └── pinets-verify.mjs      ← PineTS verification
├── docs/
│   ├── architecture-overview.md
│   ├── query-api.md
│   ├── semantic-schema.md
│   ├── graph-model.md
│   ├── WHITEPAPER.md
│   ├── ROADMAP.md
│   └── adr/                   ← ADRs (6 archived)
├── tools/
│   └── market-data/           ← IDX80 downloader + cache
├── version.json               ← Canonical version
├── CHANGELOG.md
├── LICENSE                    ← MIT
├── pyproject.toml             ← Entry points + dependencies
└── README.md
```

## Product Repos

This platform is a dependency of:

- [Papan Instrumen](https://github.com/akhmfz/papan-instrumen) — Fundamental analysis dashboard
- [Papan Gerak](https://github.com/akhmfz/papan-gerak) — Technical analysis dashboard with MTF

Both require `pine-semantic-platform >= 2.0.0`.

## Versioning

This project follows [Semantic Versioning](https://semver.org/). The canonical version is in `version.json`.

```bash
python -c "import json; print(json.load(open('version.json'))['version'])"
# → 2.0.0
```

## Release Process

```bash
# Bump patch (2.0.0 → 2.0.1)
bash scripts/release.sh patch

# Bump minor (2.0.0 → 2.1.0)
bash scripts/release.sh minor

# Bump major (2.0.0 → 3.0.0)
bash scripts/release.sh major
```

The release pipeline runs: lint → golden tests → research baseline → version bump → changelog → commit → tag.
