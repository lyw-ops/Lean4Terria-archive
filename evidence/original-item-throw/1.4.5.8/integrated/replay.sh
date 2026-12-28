#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
fixture="$(dirname "$here")"
cd "$fixture/../../.."
lake build Lean4Terria.OriginalSession
for set in dev blind blind20261118 blind_em20261119; do
  lake env lean --run "$fixture/CheckThrow.lean" "$fixture" "$set"
done
lake env lean --run "$here/SessionThrow.lean" "$fixture/harness/source/seed42_small.wld" \
  "$fixture"/results/{dev,blind20261118}/*.json
