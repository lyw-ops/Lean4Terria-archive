#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")/../.."
fixture="$PWD/.lake/original-forest-guide"
if [[ ${1:-} == --native ]]; then
  python3 -B "$fixture/capture_guide.py" | tee "$fixture/native-rolls.log"
  shift
fi
mkdir -p "$fixture/lib/Lean4Terria"
for dependency in "$PWD"/.lake/build/lib/lean/Lean4Terria/*; do
  case "${dependency##*/}" in OriginalForestGuide.*) continue ;; esac
  link="$fixture/lib/Lean4Terria/${dependency##*/}"
  if [[ ! -L "$link" && ! -e "$link" ]]; then ln -s "$dependency" "$link"; fi
done
export LEAN_PATH="$fixture/lib"
lean -o "$fixture/lib/Lean4Terria/OriginalForestGuide.olean" Lean4Terria/OriginalForestGuide.lean
lean --run "$fixture/ReplayGuide.lean" "$fixture/seed42-small-copy.wld" "$fixture/guide.json" "$@"
