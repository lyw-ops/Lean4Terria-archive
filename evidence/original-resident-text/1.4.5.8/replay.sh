#!/usr/bin/env bash
# Resident dialogue text vs vanilla Terraria 1.4.5.8 en-US: build Lean4Terria.OriginalResidentText privately and replay
# cases/text.txt, the module reading the language in place from the local Steam Terraria.exe (read only).
#   replay.sh            -> results.txt
#   replay.sh --mutant   negative controls (eight replay-side mutants, each must report a difference) -> negative-control.txt
# Nothing in the shared build, the Steam install or ~/Library/Application Support/Terraria is written.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
repo="$(cd "$here/../../.." && pwd)"
APP="${TERRARIA_APP:-$HOME/Library/Application Support/Steam/steamapps/common/Terraria/Terraria.app}"
EXE="$APP/Contents/Resources/Terraria.exe"
bash "$here/build.sh" > /dev/null
cd "$repo"
export LEAN_PATH="$here/build/lib:$(lake env printenv LEAN_PATH)"
run() { lean --run "$here/replay/ResidentText.lean" "$@" 2>&1; }
if [ "${1:-}" != "--mutant" ]; then
  set +e; run "$EXE" "$here/cases/text.txt" > "$here/results.txt"; rc=$?; set -e
  cat "$here/results.txt"; exit $rc
fi
: > "$here/negative-control.txt"
caught=0
for m in no-copy no-raw-fallback cond-invert no-localize default-bindings homeless-false no-player-name oldman-and; do
  set +e; out="$(run --mutant "$m" "$EXE" "$here/cases/text.txt")"; rc=$?; set -e
  {
    echo "== mutant $m: exit $rc, $(echo "$out" | tail -1)"
    # every count line whose two numbers differ, and the first recorded difference
    echo "$out" | python3 -I -c '
import re, sys
for l in sys.stdin:
    m = re.search(r"(\d+) / (\d+) (?:identical|texts identical)", l)
    if m and m.group(1) != m.group(2): print("  " + l.rstrip()[:200])
    elif l.startswith("  first difference"): print(l.rstrip()[:240]); break'
  } >> "$here/negative-control.txt"
  [ $rc -ne 0 ] && caught=$((caught + 1))
done
echo "mutants caught: $caught / 8" >> "$here/negative-control.txt"
cat "$here/negative-control.txt"
[ $caught -eq 8 ]
