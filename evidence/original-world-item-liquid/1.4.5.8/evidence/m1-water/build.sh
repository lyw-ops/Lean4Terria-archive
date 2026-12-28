#!/bin/bash
# Private build of Lean4Terria.OriginalWorldItemLiquid (and its new dependency OriginalPlayerWet) into .lake/original-world-item-liquid/1.4.5.8/build (the shared
# .lake/build is only read for the already-built dependencies), then helper: run a Lean file with that path first.
# usage: build.sh            -> compile the module
#        build.sh run FILE   -> lean FILE with the private olean directory on LEAN_PATH
set -euo pipefail
REPO="$(cd "$(dirname "$0")/../../.." && pwd)"; cd "$REPO"
B=".lake/original-world-item-liquid/1.4.5.8/build/lib/lean"; mkdir -p "$B/Lean4Terria"
# Lean resolves a package from one root, so the private root mirrors the shared Lean4Terria oleans as read-only
# symlinks (refreshed each run) and holds the only real file, OriginalWorldItemLiquid.olean/.ilean.
S="$PWD/.lake/build/lib/lean/Lean4Terria"
for f in "$S"/*; do
  n="$(basename "$f")"; case "$n" in OriginalWorldItemLiquid.*|OriginalPlayerWet.*) continue;; esac
  ln -sfn "$f" "$B/Lean4Terria/$n"
done
LP="$PWD/$B:$(lake env printenv LEAN_PATH | tr ':' '\n' | grep -v '/.lake/build/lib/lean$' | paste -sd: -)"
LEAN="$(lake env which lean)"          # the toolchain binary, called directly so LEAN_PATH is not replaced
# dependency: Lean4Terria.OriginalPlayerWet (Collision.WetCollision) is compiled into this private root from source
LEAN_PATH="$LP" "$LEAN" -o "$B/Lean4Terria/OriginalPlayerWet.olean" -i "$B/Lean4Terria/OriginalPlayerWet.ilean" Lean4Terria/OriginalPlayerWet.lean
if [ "${1:-}" = "run" ]; then LEAN_PATH="$LP" "$LEAN" "$2"; exit; fi
LEAN_PATH="$LP" "$LEAN" -o "$B/Lean4Terria/OriginalWorldItemLiquid.olean" -i "$B/Lean4Terria/OriginalWorldItemLiquid.ilean" Lean4Terria/OriginalWorldItemLiquid.lean
echo "built $B/Lean4Terria/OriginalWorldItemLiquid.olean"
