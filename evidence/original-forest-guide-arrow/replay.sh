#!/usr/bin/env bash
set -euo pipefail
fixture="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$fixture/../.."
if [[ "${1:-}" == "--native" ]]; then bash "$fixture/capture.sh"; fi
mkdir -p "$fixture/lean/Lean4Terria"
lake env lean -o "$fixture/lean/Lean4Terria/OriginalForestGuideArrow.olean" Lean4Terria/OriginalForestGuideArrow.lean
for artifact in "$PWD/.lake/build/lib/lean/Lean4Terria/"*; do
  target="$fixture/lean/Lean4Terria/$(basename "$artifact")"
  if [[ ! -e "$target" ]]; then ln -sf "$artifact" "$target"; fi
done
lake env bash -c 'LEAN_PATH="$1/lean:$LEAN_PATH" lean --run "$1/Replay.lean" "$1/native.json"' bash "$fixture"
