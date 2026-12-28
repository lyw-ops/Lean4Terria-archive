#!/usr/bin/env bash
# Compile Lean4Terria.OriginalItemThrow(.Data) into this private directory (build/lib) against the shared build,
# which is only read (LEAN_PATH = private first, then lake's own path). Usage: build.sh
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
repo="$(cd "$here/../../.." && pwd)"
cd "$repo"
shared="$(lake env printenv LEAN_PATH)"
export LEAN_PATH="$here/build/lib:$shared"
mkdir -p "$here/build/lib/Lean4Terria/OriginalItemThrow"
# Lean resolves a package root in the first LEAN_PATH entry that has it, so mirror the shared Lean4Terria oleans
# here as symlinks (read-only links into the shared build; nothing there is written)
python3 - "$repo/.lake/build/lib/lean/Lean4Terria" "$here/build/lib/Lean4Terria" <<'PY'
import os, sys
src, dst = sys.argv[1:]
for root, dirs, files in os.walk(src):
    rel = os.path.relpath(root, src)
    if rel.split(os.sep)[0] == "OriginalItemThrow": continue
    os.makedirs(os.path.join(dst, rel), exist_ok=True)
    for f in files:
        if rel == "." and f.startswith("OriginalItemThrow."): continue
        link = os.path.join(dst, rel, f)
        if not os.path.lexists(link): os.symlink(os.path.join(root, f), link)
PY
for m in OriginalItemThrow/Data OriginalItemThrow; do
  lean -R "$repo" -o "$here/build/lib/Lean4Terria/$m.olean" -i "$here/build/lib/Lean4Terria/$m.ilean" "Lean4Terria/$m.lean"
done
echo "built: $(ls "$here"/build/lib/Lean4Terria/OriginalItemThrow.olean)"
