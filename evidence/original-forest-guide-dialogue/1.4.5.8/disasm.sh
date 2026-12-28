#!/usr/bin/env bash
# Re-disassemble the IL read for the Guide interaction from the locally installed (read-only) Terraria 1.4.5.8:
# the desktop Terraria.exe into probe/il-desktop/, TerrariaServer.exe (what the capture host runs) into probe/il-server/.
# The dialogue methods are byte-identical between the two apart from generic method-spec token numbers.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
APP="${TERRARIA_APP:-$HOME/Library/Application Support/Steam/steamapps/common/Terraria/Terraria.app}"
cd "$here/probe"
for side in desktop server; do
  exe="$APP/Contents/Resources/$([ $side = desktop ] && echo Terraria.exe || echo TerrariaServer.exe)"
  mkdir -p il-$side
  il() { python3 -I tools/cil_probe.py "$exe" il "$1" "$2" > "il-$side/$3.il"; }
  for m in HoverOverNPCs DrawMouseOver HelpText CloseNPCChatOrSign DrawNPCChatButtons; do il Terraria.Main $m Main.$m; done
  for m in GetChat HasSpecialEventText get_CanTalk get_CanBeTalkedTo; do il Terraria.NPC $m NPC.$m; done
  for m in Update SetTalkNPC dropItemCheck LookForTileInteractions TileInteractionsCheck TileInteractionsUse TileInteractionsMouseOver; do
    il Terraria.Player $m Player.$m; done
  for m in GetWorldRegion GetTileRegion GetRanges; do il Terraria.DataStructures.TileReachCheckSettings $m TileReachCheckSettings.$m; done
  il Terraria.Localization.LocalizedText GetValueIfConditionsMet LocalizedText.GetValueIfConditionsMet
  il GuideTip Interact GuideTip.Interact
  il CloseChat Interact CloseChat.Interact
done
# the evidence handed over in ../../original-forest-dialogue must equal the desktop dumps
for f in ../../../original-forest-dialogue/*.il; do
  [ -e "il-desktop/$(basename "$f")" ] && { cmp -s "$f" "il-desktop/$(basename "$f")" && echo "same as evidence: $(basename "$f")" || echo "DIFFERS from evidence: $(basename "$f")"; }
done
shasum -a 256 "$APP/Contents/Resources/Terraria.exe" "$APP/Contents/Resources/TerrariaServer.exe" il-desktop/*.il il-server/*.il | sed "s|$APP/||" > ../il.SHA256SUMS
echo "wrote probe/il-desktop, probe/il-server and il.SHA256SUMS"
