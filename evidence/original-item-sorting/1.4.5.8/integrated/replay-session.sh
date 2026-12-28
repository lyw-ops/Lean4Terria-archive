#!/usr/bin/env bash
# Replay saved native sort fixtures through the production Lean session.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd -P)
repo=$(cd "$here/../../../.." && pwd -P)
fixture=$(mktemp "${TMPDIR:-/tmp}/lean4terria-sort-world.XXXXXXXX")
trap 'rm -f -- "$fixture"' EXIT
gzip -dc "$here/sort-input.wld.gz" > "$fixture"
cd "$repo"
lake build Lean4Terria.OriginalSession
lake env lean --run "$here/CheckSession.lean" "$here/desktop-reference.json" "$here/overflow-reference.json" "$fixture"
