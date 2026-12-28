#!/usr/bin/env bash
# Re-disassemble the IL read for the snail from the locally installed (read-only) TerrariaServer.exe 1.4.5.8 into probe/il/.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
APP="${TERRARIA_APP:-$HOME/Library/Application Support/Steam/steamapps/common/Terraria/Terraria.app}"
EXE="$APP/Contents/Resources/TerrariaServer.exe"
cd "$here/probe"; mkdir -p il
il() { python3 -I tools/cil_probe.py "$EXE" il "$1" "$2" > "il/$3.il"; }
for m in AI UpdateNPC UpdateCollision Collision_MoveSnailOnSlopes Collision_WaterCollision Collision_MoveWhileDry FindFrame CheckActive \
         GetHurtByOtherNPCs GetMeleeCollisionData TargetClosest UpdateNPC_UpdateGravity; do il Terraria.NPC $m N.$m; done
for m in TileCollision SlopeCollision WalkDownSlope; do il Terraria.Collision $m C.$m; done
{ head -1 il/N.AI.il; sed -n '/IL_32fde /,/IL_3398c /p' il/N.AI.il; } > il/N.AI.style67.il   # the aiStyle == 67 block
shasum -a 256 "$EXE" il/*.il | sed "s|$APP/||" > ../il.SHA256SUMS
echo "wrote probe/il/*.il and il.SHA256SUMS"
