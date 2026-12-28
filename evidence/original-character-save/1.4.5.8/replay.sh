#!/bin/bash
set -euo pipefail
work="$(cd "$(dirname "$0")" && pwd -P)"
cd "$work/../../.."
fixtures="$(cat "$work/fixtures.txt")"
probe="$(cat "$work/native-probe.txt")"
out="${1:-$(mktemp -d /private/tmp/lean4terria-player-check.XXXXXXXX)}"
lean_prefix="$(lean --print-prefix)"
obj=.lake/build/ir/Lean4Terria
LEAN_CC=/usr/bin/clang lake build Lean4Terria.OriginalPlayerFile:c.o playerCryptoObject
lake env lean -c "$work/Verify.c" "$work/Verify.lean"
/usr/bin/clang -O2 -I "$lean_prefix/include" -mmacosx-version-min=15.0 \
  "$work/Verify.c" "$obj"/Original{PlayerFile,Banks,Items,ItemStats,ItemUse,SaveCopy,Mining,PlayerCollision,Spawn,World,Collision,TileRules}.c.o.export \
  "$obj/UnifiedRandom.c.o.export" .lake/build/native/terraria_player_crypto.o -o "$work/verify" \
  -L "$lean_prefix/lib/lean" -L "$lean_prefix/lib" -lleancpp -lInit -lStd -lLean -lleanrt -lc++ -lgmp -luv -lssl -lcrypto
"$work/verify" "$fixtures" "$out"
python3 "$probe/verify_plr.py" "$out/codec-edited.plr"
