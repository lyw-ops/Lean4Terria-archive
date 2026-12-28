#!/usr/bin/env bash
set -euo pipefail
here="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
repo="$(cd -- "$here/../.." && pwd -P)"
cd "$repo"
native="${1:-$here/candles-2ffytyu2/native.json}"
ui="${2:-$here/buffs-ec9iga0x/native.json}"
assembly="${3:-~/Library/Application Support/Steam/steamapps/common/Terraria/Terraria.app/Contents/Resources/Terraria.exe}"
lake build Lean4Terria.OriginalCandleBuffs Lean4Terria.OriginalPlayerBuffBar
lake env lean --run "$here/Replay.lean" "$native"
lake env lean --run "$here/UIReplay.lean" "$ui" "$here/fonts" "$assembly"
