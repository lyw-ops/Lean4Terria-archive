#!/usr/bin/env bash
# Check the live Session against the saved native placement and support fixtures.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd -P)
repo=$(cd "$here/../../../.." && pwd -P)
fixture=$(mktemp "${TMPDIR:-/tmp}/lean4terria-chest-world.XXXXXXXX")
trap 'rm -f -- "$fixture"' EXIT
gzip -dc "$here/chest-input.wld.gz" > "$fixture"
cd "$repo"
lake build Lean4Terria.OriginalSession
lake env lean --run "$here/CheckSession.lean" "$here/styles.json" "$here/anchors.json" "$fixture"
