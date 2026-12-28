#!/usr/bin/env bash
# Replay the production Classic battle and contact paths against the saved vanilla captures.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
cd "$here/../../../.."
if [[ "${1:-}" == --native ]]; then
  python3 "$here/loot-native/patch-heart-light.py"
  PROBE_HOST="$here/loot-native/heart-host" python3 "$here/capture.py" > "$here/native.log"
  python3 "$here/capture-contact.py" > "$here/contact-boundary-native.log"
  python3 "$here/capture-contact-prefix.py" > "$here/contact-prefix.log"
  python3 "$here/loot-native/capture.py" > "$here/loot-native/native.log"
fi
lake build Lean4Terria.OriginalSession
lake env lean --run "$here/loot-native/LootReplay.lean" \
  "$here"/loot-native/{parts,rare,check,tracked,body,blood-moon}.json | tee "$here/loot-native/replay.log"
lake env lean --run "$here/SessionReplay.lean" "$here/contact-boundary.json" "$here"/cases/*.json \
  | tee "$here/session-replay.log"
