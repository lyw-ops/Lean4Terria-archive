#!/usr/bin/env bash
# Green Slime (netID -3) vs vanilla Terraria 1.4.5.8: rebuild, replay, negative control.
#
#   replay.sh             build Lean4Terria.OriginalGreenSlime privately and replay every cases/*.txt  -> results.txt
#   replay.sh --capture   first re-run the vanilla captures (private Mono host over the read-only Steam install)
#   replay.sh --mutant    negative control: replay with a deliberately broken copy (hit wake-up removed);
#                         it must report differences                                                   -> negative-control.txt
#
# Nothing in the shared build, the Steam install or ~/Library/Application Support/Terraria is written.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
repo="$(cd "$here/../../.." && pwd)"
mode="${1:-}"

if [ "$mode" = "--capture" ]; then
  real="$HOME/Library/Application Support/Terraria"
  touch "$here/probe/work/.run-start" 2>/dev/null || { mkdir -p "$here/probe/work"; touch "$here/probe/work/.run-start"; }
  [ -e "$here/probe/host/Probe.app/Contents/Resources/Probe.exe" ] || bash "$here/probe/tools/setup_host.sh" "$here/probe"
  rm -f "$here"/cases/*.txt
  (cd "$here/probe" && python3 capture.py | tee work/capture.log)
  rm -rf "$here"/probe/*.save "$here"/probe/*.cmd.bin "$here"/probe/*.res.bin
  n=$(find "$real" -newer "$here/probe/work/.run-start" -type f 2>/dev/null | wc -l | tr -d ' ')
  echo "files under the real Terraria save directory newer than this capture: $n" | tee "$here/probe/work/real-saves-check.txt"
  mode=""
fi

cd "$repo"
lakepath="$(lake env printenv LEAN_PATH)"
if [ "$mode" = "--mutant" ]; then
  mut="$here/mutant"
  rm -rf "$mut"; mkdir -p "$mut/src/Lean4Terria"
  # the one change: a hit no longer wakes the slime (life < lifeMax is ignored in the passive-day test)
  sed 's/!(world.dayTime \&\& n.life == n.lifeMax \&\&/!(world.dayTime \&\&/' Lean4Terria/OriginalGreenSlime.lean \
    > "$mut/src/Lean4Terria/OriginalGreenSlime.lean"
  diff Lean4Terria/OriginalGreenSlime.lean "$mut/src/Lean4Terria/OriginalGreenSlime.lean" > "$mut/mutation.diff" && {
    echo "mutation did not apply"; exit 2; } || true
  bash "$here/build.sh" "$mut/src/Lean4Terria/OriginalGreenSlime.lean" "$mut/build" > /dev/null
  set +e
  LEAN_PATH="$mut/build/lib:$lakepath" lean --run "$here/replay/Replay.lean" --quiet "$here"/cases/*.txt \
    | grep -v "identical$" > "$here/negative-control.txt"
  status=$?
  set -e
  { echo "# mutation:"; sed 's/^/# /' "$mut/mutation.diff"; } >> "$here/negative-control.txt"
  cat "$here/negative-control.txt"
  if grep -q "frames with differences 0," "$here/negative-control.txt"; then
    echo "NEGATIVE CONTROL FAILED: the broken copy was not detected"; exit 1
  fi
  echo "negative control ok: the broken copy is rejected"
  exit 0
fi

bash "$here/build.sh"
LEAN_PATH="$here/build/lib:$lakepath" lean --run "$here/replay/Replay.lean" "$here"/cases/*.txt | tee "$here/results.txt"
python3 -I "$here/replay/coverage.py" "$here"/cases/*.txt > "$here/coverage.txt"
(cd "$here" && shasum -a 256 cases/*.txt results.txt coverage.txt $(ls negative-control.txt 2>/dev/null) REPORT.md ../../../Lean4Terria/OriginalGreenSlime.lean replay/*.lean \
   replay/*.py probe/*.py > SHA256SUMS)
grep -q "frames with differences 0," "$here/results.txt"
