#!/usr/bin/env bash
# Compile Lean4Terria.OriginalForestCritter into a private directory against the shared build, which is only read:
# LEAN_PATH = private first, then lake's own path. The shared Lean4Terria oleans are mirrored as read-only symlinks
# because Lean resolves a package root in the first LEAN_PATH entry that has it.
# usage: build.sh [SOURCE.lean [BUILD_DIR]]     (defaults: Lean4Terria/OriginalForestCritter.lean, build/)
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
repo="$(cd "$here/../../.." && pwd)"
src="$(cd "$(dirname "${1:-$repo/Lean4Terria/OriginalForestCritter.lean}")" && pwd)/$(basename "${1:-OriginalForestCritter.lean}")"
out="${2:-$here/build}"
cd "$repo"
mkdir -p "$out/lib/Lean4Terria"
python3 -I - "$repo/.lake/build/lib/lean/Lean4Terria" "$out/lib/Lean4Terria" <<'PY'
import os, sys
src, dst = sys.argv[1:]
for root, dirs, files in os.walk(src):
    rel = os.path.relpath(root, src)
    os.makedirs(os.path.join(dst, rel), exist_ok=True)
    for f in files:
        if rel == "." and f.startswith("OriginalForestCritter."): continue
        link = os.path.join(dst, rel, f)
        if not os.path.lexists(link): os.symlink(os.path.join(root, f), link)
PY
export LEAN_PATH="$out/lib:$(lake env printenv LEAN_PATH)"
lean -R "$(dirname "$(dirname "$src")")" -o "$out/lib/Lean4Terria/OriginalForestCritter.olean" -i "$out/lib/Lean4Terria/OriginalForestCritter.ilean" "$src"
echo "built $out/lib/Lean4Terria/OriginalForestCritter.olean from $src"
