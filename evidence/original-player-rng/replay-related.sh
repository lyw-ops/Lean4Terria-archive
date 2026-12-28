#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")/../.."
fixtures=.lake/original-player-rng
hammer=.lake/original-hammer-foreground/1.4.5.8
wall=.lake/original-wall-work/1.4.5.8
throw=.lake/original-item-throw/1.4.5.8
bucket=.lake/original-liquid-buckets

lake build Lean4Terria.OriginalSession
hammer_cases=()
for path in "$hammer"/native/work/fg_*.json; do
  if [[ "${path##*/}" != fg_tables.json ]]; then hammer_cases+=("$path"); fi
done
lake env lean --run "$fixtures/HammerWithoutFixturePrefix.lean" "${hammer_cases[@]}"
lake env lean --run "$fixtures/WallWithoutFixturePrefix.lean" \
  "$wall"/native/work/{place,hammer}_*.json
lake env lean --run "$fixtures/ThrowWithoutFixturePrefix.lean" \
  "$throw/harness/source/seed42_small.wld" "$throw"/results/{dev,blind20261118}/*.json
world="$bucket/probe/work/seed42_buckets.wld"
if [[ ! -f "$world" ]]; then world=.lake/original-world/1.4.5.8-seed42/seed42_small.wld; fi
lake env lean --run "$fixtures/BucketsWithoutBaselineSubtraction.lean" \
  "$world" "$bucket"/out/*.vanilla.json
