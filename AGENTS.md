# Pine Semantic Platform — Opencode Guide

> Platform ini dibaca oleh OpenCode sebagai project standalone.
> Product repos (papan-instrumen, papan-gerak) menggunakan platform ini sebagai dependency.

## Structure

```
scripts/
    pine_query.py           ← CLI: semantic query engine
    pine_context.py         ← CLI: context assembly for LLM prompts
    pine_validate.py        ← CLI: patch validation pipeline
    extract_ast.py          ← Parse .pine → pine_semantic.json
    inject_graph.py         ← Inject AST edges into Graphify graph
    validate_semantic.py    ← Validate pine_semantic.json schema
    vault-fix.py            ← Fix Graphify Obsidian export artifacts
    gh-sync.sh              ← GitHub Issues + Labels sync
    lint.sh                 ← Pine Script v6 linter
    pine_query/             ← Python package
        database.py         → SemanticDB (load, index, cache)
        builtin.py          → Pine Script v6 builtin catalog (56 entries)
        semantic_diff.py    → Diff two JSON snapshots
        formatter.py        → JSON/table/markdown/mermaid output
        queries/            → 12 query handler modules
        context/            → Context assembly engine (8 modules)
        validation/         → Patch validation pipeline (7 modules)
```

## Key Commands

```bash
# Extract AST
python3 scripts/extract_ast.py --project-dir /path/to/repo

# Query
python3 scripts/pine_query.py search "pattern" --format table

# Context
python3 scripts/pine_context.py "explain scoring" --profile review

# Validate
python3 scripts/pine_validate.py --workspace .

# Golden tests
python3 tests/run_golden.py --project pi|pg|all

# Inject graph
python3 scripts/inject_graph.py /path/to/repo1 /path/to/repo2
```

## Architecture

- `extract_ast.py` → `pine_semantic.json` (AST nodes with call-parent mapping)
- `SemanticDB` indexes `pine_semantic.json` + `graph.json` at load time
- Query handlers are registered via `QUERY_REGISTRY` dict
- Context assembly uses profiles (review, implementation, architecture, bugfix) with token budgets
- Validation pipeline runs 5 checks: parser, schema, graph, golden, context
- All path resolution is relative to CWD or `--project` flag (no hardcoded paths)

## Dependencies

- Python: `pynescript`, `antlr4-python3-runtime`
- Node: `pinets` (for PineTS-based tests)
