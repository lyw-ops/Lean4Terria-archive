#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")/../.."
fixture="$PWD/.lake/original-forest-clock"
if [[ ${1:-} == --native ]]; then
  mkdir -p "$fixture/load/extended"
  python3 -B "$fixture/capture_clock.py" | tee "$fixture/native.log"
  python3 -B "$fixture/load/capture_callers.py" | tee "$fixture/load/callers.log"
  python3 -B "$fixture/load/capture_weather.py" | tee "$fixture/load/weather-native.log"
  python3 -B "$fixture/load/capture_extended.py" | tee "$fixture/load/extended/native.log"
  python3 -B "$fixture/load/capture_extended.py" --use-load-outer --reuse-host | tee "$fixture/load/extended/loaded-rng-native.log"
  python3 -B "$fixture/load/capture_extended.py" --expire --frames 12 --reuse-host | tee "$fixture/load/extended/expiry-native.log"
  python3 -B "$fixture/load/capture_extended.py" --simultaneous --frames 12 --reuse-host | tee "$fixture/load/extended/simultaneous-native.log"
fi
mkdir -p "$fixture/lib/Lean4Terria"
for dependency in "$PWD"/.lake/build/lib/lean/Lean4Terria/*; do
  case "${dependency##*/}" in OriginalForestClock.*) continue ;; esac
  link="$fixture/lib/Lean4Terria/${dependency##*/}"
  if [[ ! -L "$link" && ! -e "$link" ]]; then ln -s "$dependency" "$link"; fi
done
export LEAN_PATH="$fixture/lib"
lean -o "$fixture/lib/Lean4Terria/OriginalForestClock.olean" Lean4Terria/OriginalForestClock.lean
lean --run "$fixture/ReplayClock.lean" "$fixture/seed42-small-copy.wld" "$fixture/clock.json" "$fixture/load/callers.json" "$fixture/load/weather.json"
for route in long loaded-rng expiry simultaneous; do
  extended="$fixture/load/extended"
  lean --run "$fixture/ReplayClock.lean" --extended "$extended/weather-$route.wld" "$extended/weather-$route.json"
done
python3 -B "$fixture/load/trace_weather_events.py"
