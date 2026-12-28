#!/bin/bash
# Compare the disassembly (metadata tokens blanked) of the water-style methods in the read-only client Terraria.exe and
# the TerrariaServer.exe the probe host runs. Prints "same"/"DIFF" per method; exits non-zero on any DIFF.
set -euo pipefail
cd "$(dirname "$0")"
R="${TERRARIA_APP:-$HOME/Library/Application Support/Steam/steamapps/common/Terraria/Terraria.app}/Contents/Resources"
rc=0
for tm in Terraria.Main:CalculateWaterStyle Terraria.Main:GetPreferredBGStyleForPlayer Terraria.Main:DrawBG_HandleBackgroundTransition \
          Terraria.Main:UpdateSceneMetrics Terraria.Main:GetAreaToLight Terraria.SceneMetrics:Scan Terraria.SceneMetrics:ScanTiles \
          Terraria.SceneMetrics:ScanOnScreenTiles Terraria.SceneMetrics:AggregateTileCounts Terraria.SceneMetrics:CalculateZones \
          Terraria.SceneMetrics:Reset Terraria.SceneMetrics:.cctor Terraria.WorldGen:oceanDepths Terraria.WorldGen:GetCurrentBackgroundOfStyle \
          Terraria.Utils:ClampedInWorld Terraria.WorldBuilding.WorldUtils:ClampToWorld Terraria.Main:DrawBG Terraria.Main:DrawWaters; do
  t=${tm%%:*}; m=${tm#*:}
  h() { python3 -I tools/cil_probe.py "$R/$1" il "$t" "$m" | sed 's/(MethodDef.*//; s/tok:[0-9a-f]*/tok/g' | shasum | cut -c1-16; }
  if [ "$(h TerrariaServer.exe)" = "$(h Terraria.exe)" ]; then echo "same $t::$m"; else echo "DIFF $t::$m"; rc=1; fi
done
exit $rc
