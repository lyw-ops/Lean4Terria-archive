#!/bin/bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
repo="$(cd "$here/../../.." && pwd)"
cd "$repo"
lean_prefix="$(lean --print-prefix)"
/usr/bin/clang -std=c11 -O2 -mmacosx-version-min=15.0 \
  -I "$lean_prefix/include" -I .lake/raylib-6.2_macos/include \
  "$here/texture_sizes.c" .lake/raylib-6.2_macos/lib/libraylib.a \
  "$lean_prefix/lib/lean/libleanshared.dylib" -Wl,-rpath,"$lean_prefix/lib/lean" \
  -framework Cocoa -framework IOKit -framework OpenGL -framework CoreVideo \
  -framework CoreAudio -framework AudioToolbox -framework CoreFoundation \
  -framework CoreGraphics -framework QuartzCore -o "$here/texture-sizes"
"$here/texture-sizes" "$HOME/Library/Application Support/Steam/steamapps/common/Terraria/Terraria.app/Contents/Resources/Content" "$here/texture-sizes.tsv"
