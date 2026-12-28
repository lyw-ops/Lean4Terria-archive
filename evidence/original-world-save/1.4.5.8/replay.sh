#!/bin/bash
set -euo pipefail
work="$(cd "$(dirname "$0")" && pwd -P)"
repo="$(cd "$work/../../.." && pwd -P)"
cd "$repo"
source_world="$repo/.lake/original-world/1.4.5.8-seed42/seed42_small.wld"
out="${1:-$(mktemp -d /private/tmp/lean4terria-worldcheck.XXXXXXXX)}"
lake build Lean4Terria.OriginalSession Lean4Terria.OriginalWorldExport
lake env lean --run "$work/Verify.lean" "$source_world" "$out"
python3 "$work/check_bytes.py" "$source_world" "$out/unchanged.wld" "$out/played.wld" "$out/extended.wld"
printf 'Export fixtures in %s\n' "$out"
