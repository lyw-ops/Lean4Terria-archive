#!/usr/bin/env bash
set -euo pipefail
suite="$(cd "$(dirname "$0")" && pwd)"
cd "$suite"
PYTHONPATH="../integration/probe" python3 extract.py "../integration/out" .
lake build session-liquid-check
./.lake/build/bin/session-liquid-check "../integration/probe/work/seed42_full.wld" \
  idle.json pond_a_shaft.json pond_b_breach.json
