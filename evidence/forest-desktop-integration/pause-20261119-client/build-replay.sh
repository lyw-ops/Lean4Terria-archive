#!/bin/bash
set -euo pipefail
cd -- ~/Documents/ChatGPT/Lean4Terria
task=.lake/forest-desktop-integration/candle-client-integration
out="$task/build"
mkdir -p "$out"
lake env lean -c "$out/Replay.c" -o "$out/Replay.olean" "$task/Replay.lean" > "$out/elab.log" 2>&1
LEAN_CC=/usr/bin/clang lake env leanc -O3 -c "$out/Replay.c" -o "$out/Replay.o" -mmacosx-version-min=15.0 > "$out/cc.log" 2>&1
python3 - <<'PY'
from pathlib import Path
import hashlib,json
root=Path.cwd();out=root/'.lake/forest-desktop-integration/candle-client-integration/build'
rsp=(root/'.lake/build/bin/lean4terria.rsp').read_text()
old=str(root/'.lake/build/ir/Main.c.o.export');assert rsp.count(old)==1
(out/'Replay.rsp').write_text(rsp.replace(old,str(out/'Replay.o'),1))
files=['Lean4Terria/OriginalDesktop.lean','native/desktop.c','Lean4Terria/OriginalCombat.lean','Lean4Terria/OriginalManaRefillEffects.lean','Lean4Terria/OriginalCursorItemIcon.lean','Lean4Terria/OriginalCandlePlacement.lean','Lean4Terria/OriginalTileHitRuntime.lean','Lean4Terria/OriginalSession.lean','Lean4Terria/OriginalCandleInteraction.lean',
       'Lean4Terria/OriginalPlayerLiquidHealth.lean','Lean4Terria/OriginalHeldItemLight.lean',
       'Lean4Terria/OriginalBankMining.lean','Lean4Terria/OriginalChestMining.lean',
       'Lean4Terria/OriginalHammerForeground.lean',
       '.lake/forest-desktop-integration/candle-client-integration/Replay.lean']
files=sorted(set(files + [str(p.relative_to(root)) for p in (root/'Lean4Terria').rglob('*.lean')]
                 + ['Main.lean','lakefile.lean','lean-toolchain',
                    '.lake/forest-desktop-integration/candle-client-integration/build-replay.sh']))
(out/'source-sha256.json').write_text(json.dumps({f:hashlib.sha256((root/f).read_bytes()).hexdigest() for f in files},indent=2)+'\n')
PY
LEAN_CC=/usr/bin/clang lake env leanc -o "$out/candle-replay" @"$out/Replay.rsp" -mmacosx-version-min=15.0 > "$out/link.log" 2>&1
