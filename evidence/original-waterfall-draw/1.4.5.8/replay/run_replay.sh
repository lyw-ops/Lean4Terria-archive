#!/bin/bash
# Lean replay of every scene in in/ into DIR (default got), then compare.py DIR.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"; DIR="${1:-got}"; FILE="${2:-Replay.lean}"
mkdir -p "$HERE/$DIR"
"$HERE/../build.sh" exec "$HERE/$FILE" "$HERE/$DIR" "$HERE"/in/*.txt
python3 "$HERE/compare.py" "$DIR" ${3:-}
