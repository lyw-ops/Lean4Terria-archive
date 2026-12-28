#!/usr/bin/env bash
# Re-disassemble the natural-spawn chain from the locally installed (read-only) TerrariaServer.exe 1.4.5.8 into probe/il/,
# list every caller of NPC.SpawnNPC / Spawner.SpawnNPC / GetBasicSlimeToSpawn, and record SHA-256 of the inputs.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
APP="${TERRARIA_APP:-$HOME/Library/Application Support/Steam/steamapps/common/Terraria/Terraria.app}"
EXE="$APP/Contents/Resources/TerrariaServer.exe"
cd "$here/probe"; mkdir -p il
il() { python3 -I tools/cil_probe.py "$EXE" il "$1" "$2" > "il/$3.il"; }
il Terraria.Main UpdateWorld_SpawnNPCs M.UpdateWorld_SpawnNPCs
il Terraria.Main SwapRandom M.SwapRandom
il Terraria.NPC SpawnNPC N.SpawnNPC
il Terraria.NPC NewNPC N.NewNPC
il Terraria.NPC setFireFlyChance N.setFireFlyChance
il Terraria.NPC FindCattailTop N.FindCattailTop
il Terraria.NPC get_TooWindyForButterflies N.get_TooWindyForButterflies
il Terraria.NPC get_sWidth N.get_sWidth
il Terraria.NPC get_sHeight N.get_sHeight
il Terraria.WorldGen SolidTile3 W.SolidTile3
il Terraria.WorldGen SolidTile W.SolidTile
il Terraria.WorldGen InWorld W.InWorld
il Terraria.Utils CenteredRectangle U.CenteredRectangle
il Terraria.Utils ToTileCoordinates U.ToTileCoordinates
il Terraria.Utils SelectRandom U.SelectRandom
il Terraria.WorldBuilding.WorldUtils ClampToWorld WU.ClampToWorld
il Terraria.GameContent.Luck RollLuck L.RollLuck
il Terraria.GameContent.Luck RollOnlyBadLuckExtreme L.RollOnlyBadLuckExtreme
il Terraria.Main DoUpdateInWorld_Inner M.DoUpdateInWorld_Inner
il Terraria.Main UpdateSceneMetrics M.UpdateSceneMetrics
il Terraria.SceneMetrics Scan SM.Scan
il Terraria.SceneMetrics ScanNPCPositions SM.ScanNPCPositions
il Terraria.Player UpdateBiomes P.UpdateBiomes
il Terraria.Player UpdateSceneMetrics P.UpdateSceneMetrics
il Terraria.Player Spawn P.Spawn
il Terraria.ID.NPCID FromNetId NPCID.FromNetId
for m in anyLava lava nactive liquidType; do python3 -I tools/cil_probe.py "$EXE" il Terraria.Tile "$m"; done > il/T.methods.il
for m in .ctor SpawnNPC TrySpawnAnNPC CanSpawnEnemiesNear SetSpawnFlags GetSpawnRate GetSpawnArea FindSpawnTile GetSpawnWallType \
         PostCheckChosenSpawnTile SetSpawnFlagsForChosenTile SpawnAnNPC SyncNewlySpawnedNPCs RollLuck GetBasicSlimeToSpawn \
         GetBasicSlimeToSpawn_ChanceToBeHolidaySlime HasTileSpawnSpace CanSpawnInTiles CanSpawnInTile CheckNotSpawningOnScreen \
         FindGroundTile IsValidSpawningGroundTile ShouldSpawnInvasionEnemies GetZombieSettings GetGnomeChance SlimeRainSpawns \
         CheckToSpawnUndergroundFairy CheckToSpawnUndergroundGnomes SpawnTileOrAboveHasAnyWallInSet RollOnlyBadLuckExtreme; do
  il Spawner "$m" "S.$m"
done
python3 -I tools/cil_probe.py "$EXE" find Spawner:: > il/find_Spawner.txt
python3 -I tools/callers.py tools "$EXE" "Terraria.NPC::SpawnNPC()" "UpdateWorld_SpawnNPCs" "Spawner::SpawnNPC()" "GetBasicSlimeToSpawn" \
  "Spawner::TrySpawnAnNPC" "Spawner::SpawnAnNPC" > il/callers.txt
python3 -I tools/callers.py tools "$EXE" "Spawner::SpawnNPC(int" > il/callers_SpawnNPC_int.txt
python3 -I tools/writers.py tools "$EXE" "Player::townNPCs" "Player::nearbyActiveNPCs" "Player::activeNPCs" > il/writers_townNPCs.txt
python3 -I tools/writers.py tools "$EXE" "NPC::noSpawnCycle" > il/writers_noSpawnCycle.txt
python3 -I tools/writers.py tools "$EXE" "::butterflyChance" "::fireFlyChance" "::stinkBugChance" "::goldCritterChance" "::fireFlyFriendly" "::fireFlyMultiple" "::fairyLog" > il/writers_chances.txt
shasum -a 256 "$EXE" source/seed42_small.wld > il/inputs.sha256
(cd il && shasum -a 256 *.il *.txt > ../../il.SHA256SUMS)
echo "IL written to $here/probe/il ($(ls il/*.il | wc -l | tr -d ' ') methods); callers: $(wc -l < il/callers.txt) lines"
