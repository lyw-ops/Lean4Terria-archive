#!/usr/bin/env bash
# Scout every listed seed-42 dungeon standing spot for natural NPC 71 births.
set -euo pipefail
fixture="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
frames="${1:-12000}"
python3 -B -I -c 'import json,sys; [print(x, y) for x, y, _ in json.load(open(sys.argv[1]))["spots"]]' "$fixture/spots.json" |
  xargs -P 6 -n 2 sh -c 'python3 -B -I "$0/capture.py" scout --player "$1" "$2" --frames '"$frames"' 2>&1 | grep "^scout" || echo "FAILED $1 $2"' "$fixture"
