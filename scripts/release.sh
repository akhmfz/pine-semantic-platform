#!/usr/bin/env bash
# release.sh — Deterministic Release Pipeline
# Usage: ./scripts/release.sh [patch|minor|major]
#   patch: 2.0.0 → 2.0.1
#   minor: 2.0.0 → 2.1.0
#   major: 2.0.0 → 3.0.0
set -euo pipefail

RED='\033[0;31m'
GREEN='\033[0;32m'
NC='\033[0m'
PASS="${GREEN}✓${NC}"
FAIL="${RED}✗${NC}"

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

echo "=============================================="
echo "  pine-semantic-platform Release Pipeline"
echo "=============================================="
echo ""

BUMP="${1:-patch}"
echo "Bump: $BUMP"
echo ""

# ── Step 1: Lint ───────────────────────────────────
echo "1/7 — Lint"
if command -v ruff &>/dev/null; then
    ruff check scripts/ tests/ && echo "  $PASS ruff" || { echo "  $FAIL ruff"; exit 1; }
else
    echo "  ⚠ ruff not installed, skipping"
fi
echo ""

# ── Step 2: Golden Tests ───────────────────────────
echo "2/7 — Golden Tests"
if [ -f tests/run_golden.py ]; then
    python tests/run_golden.py --all && echo "  $PASS golden" || { echo "  $FAIL golden"; exit 1; }
else
    echo "  ⚠ golden tests not found, skipping"
fi
echo ""

# ── Step 3: Research Baseline (E2) ─────────────────
echo "3/7 — Research Baseline (E2)"
if [ -f ../research/run.py ]; then
    python ../research/run.py --experiment E2 --quick && echo "  $PASS E2" || echo "  ⚠ E2 failed (non-blocking)"
else
    echo "  ⚠ research platform not found, skipping"
fi
echo ""

# ── Step 4: Bump Version ──────────────────────────
echo "4/7 — Bump Version"

CURRENT=$(python -c "import json; print(json.load(open('version.json'))['version'])")
echo "  Current: $CURRENT"

IFS='.' read -r MAJOR MINOR PATCH <<< "$CURRENT"
case "$BUMP" in
    major) MAJOR=$((MAJOR + 1)); MINOR=0; PATCH=0 ;;
    minor) MINOR=$((MINOR + 1)); PATCH=0 ;;
    patch) PATCH=$((PATCH + 1)) ;;
    *) echo "  Unknown bump: $BUMP (use patch|minor|major)"; exit 1 ;;
esac
NEW="$MAJOR.$MINOR.$PATCH"
echo "  New:    $NEW"

# Update version.json
python -c "
import json
v = json.load(open('version.json'))
v['version'] = '$NEW'
v['released'] = '$(date +%Y-%m-%d)'
v['git'] = '$(git rev-parse HEAD 2>/dev/null || echo "HEAD")'
json.dump(v, open('version.json', 'w'), indent=2)
"
echo "  $PASS version.json"

# Update pyproject.toml
sed -i "s/^version = \"$CURRENT\"/version = \"$NEW\"/" pyproject.toml
echo "  $PASS pyproject.toml"
echo ""

# ── Step 5: Update CHANGELOG ──────────────────────
echo "5/7 — Update CHANGELOG"
DATE=$(date +%Y-%m-%d)
if head -1 CHANGELOG.md | grep -q "\[$NEW\]"; then
    echo "  ✔ $NEW entry already exists"
else
    # Insert new entry after header
    TEMP=$(mktemp)
    {
        echo "# Changelog"
        echo ""
        echo "## [$NEW] — $DATE"
        echo ""
        echo "- Version bump: $CURRENT → $NEW"
        echo ""
        cat CHANGELOG.md | tail -n +3
    } > "$TEMP"
    mv "$TEMP" CHANGELOG.md
    echo "  $PASS CHANGELOG.md"
fi
echo ""

# ── Step 6: Commit + Tag ──────────────────────────
echo "6/7 — Commit & Tag"
if git diff --quiet && git diff --cached --quiet; then
    git add version.json pyproject.toml CHANGELOG.md
    git commit -m "chore(release): v$NEW"
    git tag -a "v$NEW" -m "pine-semantic-platform v$NEW"
    echo "  $PASS commit + tag v$NEW"
else
    echo "  ⚠ Uncommitted changes, skipping commit (manual: git add && git commit)"
fi
echo ""

# ── Step 7: Push ──────────────────────────────────
echo "7/7 — Push"
echo "  To push: git push origin main --tags"
echo "  (GitHub Actions will create the Release)"

echo ""
echo "=============================================="
echo "  v$NEW ready for release"
echo "=============================================="
