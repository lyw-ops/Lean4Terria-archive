#!/bin/bash
set -euo pipefail
probe_dir="$(cd "$(dirname "$0")" && pwd)"
suite_dir="$(cd "$probe_dir/.." && pwd)"
steam_app="${TERRARIA_APP:-$HOME/Library/Application Support/Steam/steamapps/common/Terraria/Terraria.app}"
source_world="$suite_dir/../../original-world/1.4.5.8-seed42/seed42_small.wld"
cp "$source_world" "$probe_dir/seed42_small.wld"
"$probe_dir/tools/setup_host.sh" "$probe_dir"
PYTHONPATH="$probe_dir/tools" python3 "$probe_dir/rebuild_reference.py" \
  "$probe_dir" "$probe_dir/host" "$steam_app/Contents/MacOS/osx" "$probe_dir/seed42_small.wld"
