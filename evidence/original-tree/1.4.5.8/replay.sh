#!/bin/bash
set -euo pipefail
lab="$(cd "$(dirname "$0")" && pwd -P)"
cd "$lab/../../.."
world=.lake/original-world/1.4.5.8-seed42/seed42_small.wld
lake build Lean4Terria.OriginalTree
lake env lean --run "$lab/Compare.lean" "$world" "$lab/fixtures.json"
lake env lean --run "$lab/CompareMotion.lean" "$world" "$lab/motion.json"
