# Changelog

## [2.0.0] — 2026-07-09

### Added
- `pyproject.toml` with CLI entry points (`pine-query`, `pine-context`, `pine-validate`, `pine-extract`, `pine-inject-graph`, `pine-validate-semantic`)
- `version.json` — structured version metadata for CI consumption
- `CHANGELOG.md` — this file
- `LICENSE` — MIT License
- `release.sh` — deterministic release pipeline (lint → golden → validate → tag)
- `.github/workflows/release.yml` — automated GitHub Release on version tag
- Compatibility matrix in README.md
- Research integration: `tools/market-data/` downloader + `tests/e2/` experiment framework

### Changed
- Version bumped from 1.0.0 → 2.0.0 (breaking: package structure, CLI renamed from `python scripts/*.py` to `pine-*` commands)
- `scripts/` is now a proper Python package (requires `pip install -e .` or `pip install pine-semantic-platform`)
- Dependency: `pyyaml` added (required for config-driven experiments)

### Removed
- Support for running scripts directly via `python scripts/*.py` without installation (use `pine-*` CLI or `python -m scripts.*` instead)

### Fixed
- Hardcoded paths in `inject_graph.py` → parameterized via `--project-dir`

---

## [1.0.0] — 2026-06 Initial Release

- AST extraction (`extract_ast.py`)
- Semantic query engine (`pine_query.py` + `pine_query/` package)
- Context assembly (`pine_context.py`)
- Patch validation pipeline (`pine_validate.py`)
- Graph injection (`inject_graph.py`)
- Golden tests (`tests/golden/`)
- CI templates (`.github/workflows/`)
