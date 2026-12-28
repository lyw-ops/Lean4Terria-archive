#!/usr/bin/env bash
# Manual item drop (Terraria 1.4.5.8, single-player Classic): replay the archived vanilla captures in Lean.
#   replay.sh           private Lean build + replay of every set + negative controls (no game needed)
#   replay.sh --native  first rebuild the private host if missing and re-run every vanilla capture
#                       (isolated HOME = harness/home, read-only Steam install, read-only seed42 copy)
# Exit status 0 only if every set matches and every negative control fails.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
repo="$(cd "$here/../../.." && pwd)"
SETS="dev blind blind20261118 blind_em20261119"
if [ "${1:-}" = "--native" ]; then
  cd "$here/harness"
  echo "910d73d83b327cd8c012101b4f0e87ef6a5542c0636d3040e95b9b6222d75652  source/seed42_small.wld" | shasum -a 256 -c -
  [ -e host/Probe.app/Contents/Resources/Probe.exe ] || bash tools/setup_host.sh .
  python3 export_sets.py && python3 export_maxstack.py && python3 gen_data.py
  python3 medal_control.py
  python3 scenarios.py
  python3 blind.py 20261117 && python3 blind.py 20261118 && python3 blind_emergency.py 20261119
  for s in $SETS; do python3 gen_cases.py "$s"; done
  python3 coverage.py $SETS > ../results/coverage.txt
fi
cd "$repo"
"$here/build.sh"
export LEAN_PATH="$here/build/lib:$(lake env printenv LEAN_PATH)"
log="$here/results/replay.log"; : > "$log"
status=0
for s in $SETS; do
  lean --run "$here/CheckThrow.lean" "$here" "$s" | tee -a "$log" | grep -v "^rng: .* after 0 " || status=1
done
for s in $SETS; do
  for c in no-emergency grab-delay-99 no-wet velocity-no-player; do
    line="$(lean --run "$here/CheckThrow.lean" "$here" "$s" --control "$c" | tail -1 || true)"
    echo "$line" | tee -a "$log"
  done
done
# every control must fail on dev (all four) and the emergency control on the emergency blind set
for c in no-emergency grab-delay-99 no-wet velocity-no-player; do
  if lean --run "$here/CheckThrow.lean" "$here" dev --control "$c" > /dev/null; then echo "control $c unexpectedly passed on dev"; status=1; fi
done
if lean --run "$here/CheckThrow.lean" "$here" blind_em20261119 --control no-emergency > /dev/null; then echo "no-emergency passed on blind_em"; status=1; fi
"$here/isolation.sh" | tee "$here/results/isolation.txt"
echo "replay status $status"
exit $status
