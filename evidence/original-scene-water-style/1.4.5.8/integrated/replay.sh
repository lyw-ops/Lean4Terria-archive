#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd -P)
cd "$here/../../../.."
temporary=$(mktemp -d /private/tmp/lean4terria-waterstyle-test.XXXXXXXX)
trap 'rm -f "$temporary/fountain.wld"; rmdir "$temporary"' EXIT
if ! [[ -f .lake/build/lib/lean/Lean4Terria/OriginalDesktopLiquid.olean ]]; then
  lake build Lean4Terria.OriginalDesktopLiquid
fi
bash "$here/../run.sh" replay
python3 "$here/header-check.py" | tee "$here/header-check.log"
lake env lean --run "$here/DesktopWater.lean" \
  .lake/original-liquid-render/1.4.5.8/integrated/four-basins.wld \
  "$temporary/fountain.wld" | tee "$here/desktop-water.log"
python3 "$here/native-desktop-water.py" "$temporary/fountain.wld" | tee "$here/native-desktop-water.log"
if [[ -f "$here/fountain-played.wld" ]]; then
  python3 "$here/native-desktop-water.py" "$here/fountain-played.wld" | tee "$here/f5-readback.log"
fi
lean_prefix=$(lean --print-prefix)
ray="$PWD/.lake/raylib-6.2_macos"
/usr/bin/clang -mmacosx-version-min=15.0 -O2 -I"$PWD" -I"$lean_prefix/include" -I"$ray/include" \
  "$here/atlas-check.c" "$ray/lib/libraylib.a" -L"$lean_prefix/lib/lean" \
  -Wl,-rpath,"$lean_prefix/lib/lean" -lleanshared -framework Cocoa -framework IOKit \
  -framework OpenGL -framework CoreVideo -framework CoreAudio -framework AudioToolbox \
  -framework CoreFoundation -framework CoreGraphics -framework QuartzCore -o "$here/atlas-check"
"$here/atlas-check" | tee "$here/atlas-check.log"
