#!/usr/bin/env bash
# Re-disassemble the NPC.UpdateNPC chain the bunny runs from the locally installed (read-only) TerrariaServer.exe 1.4.5.8
# into probe/il/ and record SHA-256 of the inputs. The executed subset per method is ../il-coverage/ (capture.sh).
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
APP="${TERRARIA_APP:-$HOME/Library/Application Support/Steam/steamapps/common/Terraria/Terraria.app}"
EXE="$APP/Contents/Resources/TerrariaServer.exe"
cd "$here/probe"; mkdir -p il
il() { python3 -I tools/cil_probe.py "$EXE" il "$1" "$2" > "il/$3.il"; }
il Terraria.Main UpdateWorld_NPCs M.UpdateWorld_NPCs
for m in UpdateNPC AI_007_TownEntities FindFrame CheckActive UpdateCollision UpdateHomeTileState UpdateNetworkCode \
         Collision_MoveWhileDry Collision_MoveWhileWet Collision_MoveSlopesAndStairFall GetHurtByOtherNPCs; do il Terraria.NPC $m N.$m; done
for m in TileCollision StepUp SlopeCollision WalkDownSlope WetCollision DrownCollision LavaCollision SolidTiles SolidTilesVersatile \
         SwitchTiles StepConveyorBelt; do il Terraria.Collision $m C.$m; done
il Terraria.Dust NewDust D.NewDust
shasum -a 256 "$EXE" il/*.il | sed "s|$APP/||" > ../il.SHA256SUMS
echo "wrote probe/il/*.il and il.SHA256SUMS"
