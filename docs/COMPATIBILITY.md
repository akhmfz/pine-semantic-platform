# Compatibility Matrix

> Platform version vs product version compatibility.

## Current

| Platform | Papan Instrumen | Papan Gerak | Status |
|----------|-----------------|-------------|--------|
| 2.0.x    | 1.2+            | 1.2+        | ✅ Active |
| 1.0.x    | 1.3.x           | 0.2.x       | ⏳ Legacy |

## Rules

1. **Minor version bump** on platform (1.0 → 1.1): Both products SHOULD work without changes.
2. **Major version bump** on platform (1.x → 2.x): Products MUST be tested before upgrading.
3. **Product versions are independent** — each product pins its platform dependency.

## Testing

Before releasing a new platform version:

```bash
# Test Papan Instrumen
cd ../papan-instrumen
pip install -e ../pine-semantic-platform
npm test
python3 ../pine-semantic-platform/tests/run_golden.py --project pi

# Test Papan Gerak
cd ../papan-gerak
pip install -e ../pine-semantic-platform
npm test
python3 ../pine-semantic-platform/tests/run_golden.py --project pg
```

## Version History

| Platform | Date | Changes | PI Compat | PG Compat |
|----------|------|---------|-----------|-----------|
| 2.0.0    | 2026-07-09 | Proper Python package, CLI entry points, GitHub release, research platform | 1.2+ | 1.2+ |
| 1.0.0    | 2026-07-08 | Initial extraction from papan-instrumen | 1.3.x | 0.2.x |
