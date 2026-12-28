#!/bin/bash
set -euo pipefail
work="$(cd "$(dirname "$0")" && pwd)"
repo="$(cd "$work/../../.." && pwd)"
cd "$repo"
world="$repo/.lake/original-world/1.4.5.8-seed42/seed42_small.wld"
if [[ "${1:-}" == "--regenerate" ]]; then
  terraria_app="${TERRARIA_APP:-$HOME/Library/Application Support/Steam/steamapps/common/Terraria/Terraria.app}"
  cp "$world" "$work/seed42_small.wld"
  "$work/tools/setup_host.sh" "$work"
  for scope in mixed world world-after; do
    python3 "$work/tools/frame_reference.py" "$work" "$terraria_app/Contents/MacOS/osx" "$scope"
  done
  python3 - "$work" <<'PY'
import json,struct,sys
from pathlib import Path
work=Path(sys.argv[1])
native=json.loads((work/"frames-mixed.json").read_text())
with (work/"atlas.bin").open("wb") as f:
    for row in native.values():
        for x,y in row["frames"]:
            f.write(struct.pack("<HH",x,y))
PY
fi
lake build Lean4Terria.OriginalDesktop
lake env lean --run "$work/AtlasCheck.lean" "$work/atlas.bin" "$world" "$work/seed42-frames.json" |
  tee "$work/results.txt"
lake env lean --run "$work/ReframeCheck.lean" "$world" "$work/seed42-frames-after.json" |
  tee "$work/reframe-results.txt"
