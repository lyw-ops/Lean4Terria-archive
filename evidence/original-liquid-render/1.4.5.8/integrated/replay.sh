#!/bin/bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
cd "$here/../../../.."
bash "$here/../run.sh" replay
if [[ "${1:-}" == "--capture-shimmer" ]]; then
  python3 "$here/sample-shimmer.py"
fi
python3 "$here/replay-shimmer.py"
p=$(lean --print-prefix)
ray="$PWD/.lake/raylib-6.2_macos"
/usr/bin/clang -mmacosx-version-min=15.0 -O2 -I"$PWD" -I"$p/include" -I"$ray/include" "$here/compositor.c" "$ray/lib/libraylib.a" \
  -L"$p/lib/lean" -Wl,-rpath,"$p/lib/lean" -lleanshared \
  -framework Cocoa -framework IOKit -framework OpenGL -framework CoreVideo -framework CoreAudio \
  -framework AudioToolbox -framework CoreFoundation -framework CoreGraphics -framework QuartzCore \
  -o "$here/compositor"
"$here/compositor"
python3 "$here/readback.py" "$here/four-basins-export-final.wld"
