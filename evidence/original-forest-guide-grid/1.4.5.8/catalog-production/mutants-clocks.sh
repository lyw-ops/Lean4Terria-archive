#!/usr/bin/env bash
# Negative controls for the clock functions (OriginalItemIcon): mutated copies built privately, replayed with
# replay/Clocks.lean. -> negative-control-clocks.txt
set -uo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
repo="$(cd "$here/../../../.." && pwd)"
mkdir -p "$here/mutant-clocks"; : > "$here/negative-control-clocks.txt"
run() {
  name=$1; from=$2; to=$3
  d="$here/mutant-clocks/$name"; mkdir -p "$d"
  python3 -I - "$repo/Lean4Terria/OriginalItemIcon.lean" "$d/src.lean" "$from" "$to" <<'PY'
import sys
s = open(sys.argv[1]).read(); a, b = sys.argv[3], sys.argv[4]
assert s.count(a) == 1, a
open(sys.argv[2], "w").write(s.replace(a, b))
PY
  diff -u "$repo/Lean4Terria/OriginalItemIcon.lean" "$d/src.lean" > "$d/mutation.diff"
  ICON_SRC="$d/src.lean" "$here/build.sh" "$d/build" > "$d/build.log" 2>&1 || { echo "$name: build failed" >> "$here/negative-control-clocks.txt"; return; }
  ( cd "$repo"; LEAN_PATH="$d/build/lib:$(lake env printenv LEAN_PATH)" lean --run "$here/replay/Clocks.lean" "$here/cases" > "$d/results.txt" 2>&1 )
  rm -rf "$d/build"
  echo "$name: $(grep -v '^  first' "$d/results.txt" | tr '\n' ' ')" >> "$here/negative-control-clocks.txt"
}
run net-divide-1e7 'let x := Float.ofNat totalGameTimeTicks * secondsPerTick' 'let x := Float.ofNat totalGameTimeTicks / 10000000'
run no-wrap 'let r := x - n * 3600' 'let r := x - n * 0'
run pause-ignored '  if gamePaused then return r' '  if false then return r'
run turn-at-float-0.7 'if r.essScale.toFloat < 0.7 then' 'if r.essScale < 0.7 then'
run bottom-0.7-exact 'essDir := 1, essScale := 0.699999988079071' 'essDir := 1, essScale := 0.7000001'
run first-ess-0.99 '  essScale : Float32 := 1' '  essScale : Float32 := 0.99'
cat "$here/negative-control-clocks.txt"
