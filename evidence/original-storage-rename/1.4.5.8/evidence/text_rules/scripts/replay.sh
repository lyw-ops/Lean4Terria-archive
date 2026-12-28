#!/usr/bin/env bash
# Chest / dresser rename (Terraria 1.4.5.8): replay the archived original results in Lean.
#   replay.sh           Lean checks only (no game needed)
#   replay.sh --native  also rebuild the private host and re-run every original probe (isolated HOME,
#                       read-only Steam install, read-only seed42 copy), then check
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
repo="$(cd "$here/../../.." && pwd)"
if [ "${1:-}" = "--native" ]; then
  cd "$here/harness"
  [ -e host/Probe.app/Contents/Resources/Probe.exe ] || bash tools/setup_host.sh .
  python3 probe_lang.py
  (cd "$here" && python3 gen_lean_data.py)
  for c in text text_blind_70317 text_blind_70318; do python3 text_rules.py "../cases/$c.json" "../results/$c.json"; done
  python3 wld_rename.py abc
  python3 save_lone.py || true
  python3 probe_open_vk.py || true
fi
cd "$repo"
lake build Lean4Terria.OriginalStorageRename Lean4Terria.OriginalWorld
lake env lean --run "$here/CheckRename.lean" "$here"
if [ "${1:-}" = "--native" ]; then
  (cd "$here/harness" && python3 wld_rename.py d)
  lake env lean --run "$here/CheckRename.lean" "$here"
fi
