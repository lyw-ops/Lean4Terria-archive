#!/bin/bash
# ITERATION ONLY: run a capture directory through a dev replay.   usage: run-dev.sh EXE RUN_DIR
set -euo pipefail
cd -- ~/Lean4Terria
exe="$1"; run="$2"; out=.lake/forest-desktop-integration/death-runtime/dev-traces; mkdir -p "$out"
python3 - "$run" "$out" <<'PY'
import json,sys
from pathlib import Path
run=Path(sys.argv[1]).resolve(); out=Path(sys.argv[2])
native=json.loads((run/'native.json').read_text())
native['declaredClientEvents']=str(run/'client-events.ndjson')
native['declaredTextures']=json.loads((run/'textures.json').read_text())
native['declaredNormalizedLights']=True
(out/(run.name+'-declared.json')).write_text(json.dumps(native))
PY
"$exe" "$run/world.wld" "$out/$(basename "$run")-declared.json" 2>&1 | cut -c1-600 | head -40
