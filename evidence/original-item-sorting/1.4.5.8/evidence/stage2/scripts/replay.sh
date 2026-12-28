#!/usr/bin/env bash
# Re-run Sort Items on vanilla Terraria 1.4.5.8 and replay every case in Lean, slot by slot.
#   replay.sh            -> Lean check of the archived original results (no game needed)
#   replay.sh --native   -> also rebuild the private host, re-export the tables, re-run every case on the
#                           original game (isolated HOME, read-only Steam install, read-only world copy)
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
repo="$(cd "$here/../../.." && pwd)"
if [ "${1:-}" = "--native" ]; then
  cd "$here/harness"
  [ -e host/Probe.app/Contents/Resources/Probe.exe ] || bash tools/setup_host.sh .
  python3 export_tables.py 0 6196 && python3 export_ammo.py
  cd "$here"; python3 gen_lean_data.py
  for c in smoke dev blind_911317 inventory inventory_blind_52021; do
    [ -e "cases/$c.json" ] && (cd harness && python3 sort_cases.py "../cases/$c.json" "../results/$c.json")
  done
  (cd harness && python3 native_ui.py)
fi
cd "$repo"
lake build Lean4Terria.OriginalItemSorting
results=()
for c in smoke dev blind_911317 native_ui inventory inventory_blind_52021; do
  [ -e "$here/results/$c.json" ] && results+=("$here/results/$c.json")
done
lake env lean --run "$here/CheckSort.lean" --flags "$here/data/item_flags.json" "${results[@]}"
