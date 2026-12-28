#!/bin/bash
# Negative controls: each mutant changes one vanilla detail of Lean4Terria/OriginalStarterMelee.lean in a private copy,
# compiles it into build-mutant/ (the repo source and ../build stay untouched) and runs the replay; every mutant must
# make the replay report disagreements.   usage: lean/mutants.sh
set -uo pipefail
HERE="$(cd "$(dirname "$0")" && pwd -P)"
REPO="$(cd "$HERE/../../../.." && pwd -P)"
MB="$HERE/build-mutant"; SRC="$REPO/Lean4Terria/OriginalStarterMelee.lean"
rm -rf "$MB"; mkdir -p "$MB/Lean4Terria"
for f in "$HERE/../build/Lean4Terria/"*; do n=$(basename "$f"); case "$n" in OriginalStarterMelee.olean|OriginalStarterMelee.ilean) continue;; esac; ln -s "$(readlink "$f" || echo "$f")" "$MB/Lean4Terria/$n"; done
for f in "$HERE/../build/"Lean4Terria.*; do [ -e "$f" ] && ln -s "$(readlink "$f" || echo "$f")" "$MB/"; done
base=$(cd "$HERE" && LEAN_PATH="$HERE/../build" lean --run MeleeReplay.lean 2>&1 | tail -1); echo "baseline: $base"
b=${base#TOTAL }; base_ok=${b%%/*}
caught=0; i=0
N=$(python3 -I "$HERE/mutate.py" count)
for idx in $(seq 0 $((N-1))); do
  i=$((idx+1)); mkdir -p "$MB/src/Lean4Terria"
  name=$(python3 -I "$HERE/mutate.py" $idx "$SRC" "$MB/src/Lean4Terria/OriginalStarterMelee.lean") || { echo "mutant $i ($name): replacement did not apply"; continue; }
  (cd "$REPO" && LEAN_PATH="$MB" lean --root="$MB/src" -o "$MB/Lean4Terria/OriginalStarterMelee.olean" "$MB/src/Lean4Terria/OriginalStarterMelee.lean" >/dev/null 2>&1) || { echo "mutant $i: does not compile"; continue; }
  r=$(cd "$HERE" && LEAN_PATH="$MB" lean --run MeleeReplay.lean 2>&1 | tail -1)
  case "$r" in TOTAL*) a=${r#TOTAL }; ok=${a%%/*}; rest=${a#*/}; tot=${rest%% *};; *) ok=0; tot=0;; esac
  if [ "$ok" -lt "$base_ok" ]; then caught=$((caught+1)); echo "mutant $i ($name) caught: $r"; else echo "mutant $i ($name) NOT caught: $r"; fi
done
echo "negative controls caught: $caught/$N"
