#!/usr/bin/env bash
# Compile Lean4Terria.OriginalForestChatLayout (and its generated Fonts data) into a private directory against the shared
# build, which is only read: LEAN_PATH = private first, then lake's own path; the shared oleans are mirrored as read-only
# symlinks. usage: build.sh [SOURCE.lean [BUILD_DIR]]   (defaults: Lean4Terria/OriginalForestChatLayout.lean, build/)
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
repo="$(cd "$here/../../.." && pwd)"
src="$(cd "$(dirname "${1:-$repo/Lean4Terria/OriginalForestChatLayout.lean}")" && pwd)/$(basename "${1:-OriginalForestChatLayout.lean}")"
out="${2:-$here/build}"
cd "$repo"
mkdir -p "$out/lib/Lean4Terria/OriginalForestChatLayout"
python3 -I - "$repo/.lake/build/lib/lean/Lean4Terria" "$out/lib/Lean4Terria" <<'PY'
import os, sys
src, dst = sys.argv[1:]
for root, dirs, files in os.walk(src):
    rel = os.path.relpath(root, src)
    if rel.startswith("OriginalForestChatLayout"): continue
    os.makedirs(os.path.join(dst, rel), exist_ok=True)
    for f in files:
        if rel == "." and f.startswith("OriginalForestChatLayout."): continue
        link = os.path.join(dst, rel, f)
        if not os.path.lexists(link): os.symlink(os.path.join(root, f), link)
PY
export LEAN_PATH="$out/lib:$(lake env printenv LEAN_PATH)"
fonts="$here/fixture/Lean4Terria/OriginalForestChatLayout/Fonts.lean"
lean -R "$here/fixture" -o "$out/lib/Lean4Terria/OriginalForestChatLayout/Fonts.olean" -i "$out/lib/Lean4Terria/OriginalForestChatLayout/Fonts.ilean" "$fonts"
lean -R "$(dirname "$(dirname "$src")")" -o "$out/lib/Lean4Terria/OriginalForestChatLayout.olean" -i "$out/lib/Lean4Terria/OriginalForestChatLayout.ilean" "$src"
echo "built $out/lib/Lean4Terria/OriginalForestChatLayout.olean from $src"
