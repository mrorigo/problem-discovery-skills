#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

echo "==> Checking JSON schemas & worked examples parse cleanly"
python3 - <<'PY'
import json
from pathlib import Path

for p in sorted(Path("schemas").glob("*.json")):
    json.loads(p.read_text(encoding="utf-8"))
    print("  OK schema:", p)
PY

echo "==> Running unit test suite"
python3 -m unittest discover -s tests -v

echo "==> Running definition-gate on worked examples"
./bin/discover --discovery-dir examples gate brownfield-slow-onboarding --no-marker
./bin/discover --discovery-dir examples gate greenfield-local-receipts --no-marker

echo "==> Running doctor"
./bin/discover doctor

echo "ALL CHECKS PASSED."
