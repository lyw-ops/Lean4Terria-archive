#!/usr/bin/env bash
# Compile OriginalForestGuideCraftGridLayout, OriginalForestGuideCraftGridCatalog (+ its Data) and the replay into a private directory against the shared
# build, which is only read (LEAN_PATH: private first; the shared Lean4Terria oleans mirrored as symlinks).
# usage: [ICON_SRC=… LAYOUT_SRC=… CATALOG_SRC=mutated.lean] build.sh [BUILD_DIR]
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
repo="$(cd "$here/../../../.." && pwd)"
out="${1:-$here/build}"
cd "$repo"
mkdir -p "$out/lib/Lean4Terria/OriginalForestGuideCraftGridCatalog"
python3 -I - "$repo/.lake/build/lib/lean/Lean4Terria" "$out/lib/Lean4Terria" <<'PY'
import os, sys
src, dst = sys.argv[1:]
for root, dirs, files in os.walk(src):
    rel = os.path.relpath(root, src)
    if rel.startswith("OriginalForestGuideCraftGridCatalog"): continue
    os.makedirs(os.path.join(dst, rel), exist_ok=True)
    for f in files:
        if rel == "." and f.startswith(("OriginalForestGuideCraftGridCatalog.", "OriginalForestGuideCraftGridLayout.", "OriginalItemIcon.", "OriginalInventoryItemDrawing.")): continue
        link = os.path.join(dst, rel, f)
        if not os.path.lexists(link): os.symlink(os.path.join(root, f), link)
PY
export LEAN_PATH="$out/lib:$(lake env printenv LEAN_PATH)"
c() { lean -R "$repo" -o "$out/lib/$1.olean" -i "$out/lib/$1.ilean" "${2:-$repo/$1.lean}"; echo "built $1"; }
c Lean4Terria/OriginalItemIcon "${ICON_SRC:-}"
c Lean4Terria/OriginalForestGuideCraftGridLayout "${LAYOUT_SRC:-}"
c Lean4Terria/OriginalForestGuideCraftGridCatalog/Data
c Lean4Terria/OriginalForestGuideCraftGridCatalog "${CATALOG_SRC:-}"     # *_SRC: a mutated copy (mutants.sh)
c Lean4Terria/OriginalInventoryItemDrawing "${INVENTORY_SRC:-}"
