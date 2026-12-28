#!/bin/bash
# Void Bag pickup overflow (1.4.5.8 Classic): native capture -> fixture -> Lean draft replay.
# usage: replay.sh [--native]     --native re-runs the vanilla capture first (about 45 s); default replays the saved capture.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="$ROOT/1.4.5.8"
if [ "${1:-}" = "--native" ]; then "$ROOT/native/run.sh"; fi
cd "$ROOT/native"
python3 export_fixture.py
python3 gen_tables.py > /dev/null
cp work/tables-crosscheck.txt "$OUT/tables-crosscheck.txt"
cd "$ROOT/draft"
lake build replay 2>&1 | tail -1
.lake/build/bin/replay fixture/steps.json | tee "$OUT/results.txt" | tail -1
