#!/bin/bash
# Private build of Lean4Terria/OriginalHammerForeground*.lean against the repo's existing .lake/build oleans
# (read only: symlink mirror, no lake build in the repo). Output: lean/build/
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$HERE/../../../.." && pwd)"
cd "$HERE"
rm -rf build && mkdir -p build/Lean4Terria/OriginalHammerForeground
for f in "$REPO"/.lake/build/lib/lean/Lean4Terria/* "$REPO"/.lake/build/lib/lean/Lean4Terria.*; do
  [ -e "$f" ] || continue
  case "$(basename "$f")" in OriginalHammerForeground*) ;; *) ln -s "$f" "build/Lean4Terria/$(basename "$f")";; esac
done
for m in OriginalHammerForeground/Tables OriginalHammerForeground; do
  (cd "$REPO" && LEAN_PATH="$HERE/build" lean --root=. -o "$HERE/build/Lean4Terria/$m.olean" "Lean4Terria/$m.lean")
done
