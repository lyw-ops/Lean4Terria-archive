#!/bin/bash
# Private build of Lean4Terria.OriginalWaterfallDraw into .lake/original-waterfall-draw/1.4.5.8/build (the shared
# .lake/build is only read for the already-built dependencies), then helper: run a Lean file with that path first.
# usage: build.sh            -> compile the module
#        build.sh run FILE   -> lean FILE with the private olean directory on LEAN_PATH
#        build.sh exec FILE ARGS... -> lean --run FILE ARGS (same LEAN_PATH)
set -euo pipefail
REPO="$(cd "$(dirname "$0")/../../.." && pwd)"; cd "$REPO"
B=".lake/original-waterfall-draw/1.4.5.8/build/lib/lean"; mkdir -p "$B/Lean4Terria"
# Lean resolves a package from one root, so the private root mirrors the shared Lean4Terria oleans as read-only
# symlinks (refreshed each run) and holds the only real file, OriginalWaterfallDraw.olean/.ilean.
S="$PWD/.lake/build/lib/lean/Lean4Terria"
for f in "$S"/*; do
  n="$(basename "$f")"; case "$n" in OriginalWaterfallDraw.*) continue;; esac
  ln -sfn "$f" "$B/Lean4Terria/$n"
done
LP="$PWD/$B:$(lake env printenv LEAN_PATH | tr ':' '\n' | grep -v '/.lake/build/lib/lean$' | paste -sd: -)"
LEAN="$(lake env which lean)"          # the toolchain binary, called directly so LEAN_PATH is not replaced
if [ "${1:-}" = "run" ]; then LEAN_PATH="$LP" "$LEAN" "$2"; exit; fi
if [ "${1:-}" = "exec" ]; then shift; F="$1"; shift; LEAN_PATH="$LP" "$LEAN" --run "$F" "$@"; exit; fi
LEAN_PATH="$LP" "$LEAN" -o "$B/Lean4Terria/OriginalWaterfallDraw.olean" -i "$B/Lean4Terria/OriginalWaterfallDraw.ilean" Lean4Terria/OriginalWaterfallDraw.lean
echo "built $B/Lean4Terria/OriginalWaterfallDraw.olean"
