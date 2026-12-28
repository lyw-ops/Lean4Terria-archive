#!/bin/bash
# Private build of Lean4Terria/OriginalPlatformFraming.lean against the repo's existing .lake/build oleans
# (read only: symlink mirror, no lake build in the repo). Output: lean/build/
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$HERE/../../../.." && pwd)"
cd "$HERE"
rm -rf build && mkdir -p build/Lean4Terria
for f in "$REPO"/.lake/build/lib/lean/Lean4Terria/*; do
  case "$(basename "$f")" in OriginalPlatformFraming*) ;; *) ln -s "$f" "build/Lean4Terria/$(basename "$f")";; esac
done
(cd "$REPO" && LEAN_PATH="$HERE/build" lean --root=. -o "$HERE/build/Lean4Terria/OriginalPlatformFraming.olean" "Lean4Terria/OriginalPlatformFraming.lean")
