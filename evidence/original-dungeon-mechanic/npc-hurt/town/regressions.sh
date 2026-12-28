#!/usr/bin/env bash
set -euo pipefail
here="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
build="$("$here/build.sh" OriginalDungeonMechanic OriginalForestGuide)"
trap 'rm -rf -- "$build"' EXIT
cd "$here/../../../.."
export LEAN_PATH="$build"
parent="$here/.."
lean --run "$parent/HurtReplay.lean" "$parent/combat-hurt-w1y2ueit/native.json"
lean --run "$parent/EdgesReplay.lean" "$parent/combat-edges-vq8c9xc2/native.json" "$parent/mechanic-names.json"
lean --run "$parent/Replay.lean" \
  "$parent/session-3246-566-_dej8xb0/native.json" \
  "$parent/session-3246-566-nezjny55/native.json" \
  "$parent/session-3247-726-x2knqvad/native.json" \
  "$parent/session-3387-604-az3e79ao/native.json"
lean --run .lake/original-forest-guide/ReplayGuide.lean \
  .lake/original-forest-guide/seed42-small-copy.wld .lake/original-forest-guide/guide.json
