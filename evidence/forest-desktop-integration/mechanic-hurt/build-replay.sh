#!/bin/bash
set -euo pipefail
cd -- ~/Documents/ChatGPT/Lean4Terria
out=.lake/forest-desktop-integration/mechanic-hurt
lake env lean -c "$out/SessionReplay.c" -o "$out/SessionReplay.olean" "$out/SessionReplay.lean" > "$out/probe-build.log" 2>&1
LEAN_CC=/usr/bin/clang lake env leanc -O3 -c "$out/SessionReplay.c" -o "$out/SessionReplay.o" -mmacosx-version-min=15.0 > "$out/probe-cc.log" 2>&1
python3 - <<'PYGEN'
from pathlib import Path
p=Path('.lake/build/bin/lean4terria.rsp')
s=p.read_text()
a=str(Path('.lake/build/ir/Main.c.o.export').resolve())
assert a in s
Path('.lake/forest-desktop-integration/mechanic-hurt/SessionReplay.rsp').write_text(s.replace(a,str(Path('.lake/forest-desktop-integration/mechanic-hurt/SessionReplay.o').resolve()),1))
PYGEN
LEAN_CC=/usr/bin/clang lake env leanc -o "$out/session-replay-native" @"$out/SessionReplay.rsp" -mmacosx-version-min=15.0 > "$out/probe-link.log" 2>&1
