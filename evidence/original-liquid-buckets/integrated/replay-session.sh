#!/usr/bin/env bash
# Replay native bucket captures through the production OriginalSession.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd -P)
bucket=$(cd "$here/.." && pwd -P)
world="$bucket/probe/work/seed42_buckets.wld"
[[ -f "$world" ]] || world="$bucket/../original-world/1.4.5.8-seed42/seed42_small.wld"
if [[ $# -eq 0 ]]; then
  cases=("$bucket"/out/*.vanilla.json)
else
  cases=()
  for scenario in "$@"; do cases+=("$bucket/out/$scenario.vanilla.json"); done
fi
cd "$here"
lake build
exec .lake/build/bin/bucket-session-check "$world" "${cases[@]}"
