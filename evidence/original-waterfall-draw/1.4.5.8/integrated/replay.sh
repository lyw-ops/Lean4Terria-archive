#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd -P)
cd "$here/../../../.."
lake build Lean4Terria.OriginalDesktopWaterfall
bash "$here/../run.sh" replay
python3 "$here/check-colors.py" | tee "$here/color-replay.log"
python3 "$here/check-clock.py" | tee "$here/clock-replay.log"
lake env lean --run "$here/LiveSources.lean" | tee "$here/live-sources.log"
lake env lean --run "$here/DesktopWorld.lean" "$here/waterfall-preview.wld" | tee "$here/fixture.log"
python3 "$here/native-sources.py" "$here/waterfall-preview.wld" "$here/fixture.log" | tee "$here/native-sources.log"
lake env lean --run "$here/DesktopWorld.lean" "$here/waterfall-played.wld" | tee "$here/f5-lean.log"
python3 "$here/native-sources.py" "$here/waterfall-played.wld" "$here/f5-lean.log" | tee "$here/f5-native.log"
lean_prefix=$(lean --print-prefix)
ray="$PWD/.lake/raylib-6.2_macos"
/usr/bin/clang -mmacosx-version-min=15.0 -O2 -I"$PWD" -I"$lean_prefix/include" -I"$ray/include" \
  "$here/check-quad.c" "$ray/lib/libraylib.a" -L"$lean_prefix/lib/lean" \
  -Wl,-rpath,"$lean_prefix/lib/lean" -lleanshared -framework Cocoa -framework IOKit \
  -framework OpenGL -framework CoreVideo -framework CoreAudio -framework AudioToolbox \
  -framework CoreFoundation -framework CoreGraphics -framework QuartzCore -o "$here/check-quad"
"$here/check-quad" | tee "$here/quad-check.log"
