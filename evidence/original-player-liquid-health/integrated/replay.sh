#!/bin/bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd -P)
suite=$(cd "$here/.." && pwd -P)
cd "$suite/../.."
lake build Lean4Terria.OriginalSession Lean4Terria.OriginalPlayerFile
if [[ "${1:-}" == "--capture-respawn" ]]; then python3 "$here/capture_respawn.py"; fi
lake env lean --run "$here/SessionReplay.lean" "$suite/probe/work/seed42_health.wld" \
  "$here/respawn-native.json" "$suite"/out/vanilla/*.json
fixture_key=6800330079005f006700550079005a00
openssl enc -d -aes-128-cbc -K "$fixture_key" -iv "$fixture_key" \
  -in "$here/health-input.plr" -out "$here/health-input.bin"
lake env lean --run "$here/PlayerFileReplay.lean" "$here/health-input.bin" "$here"
