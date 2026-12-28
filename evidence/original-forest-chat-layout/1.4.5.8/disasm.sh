#!/usr/bin/env bash
# Re-disassemble the IL read for the chat panel from the locally installed (read-only) Terraria 1.4.5.8: Terraria.exe
# (desktop) -> probe/il-desktop/, ReLogic.dll (embedded in Terraria.exe; the host's extracted copy) -> probe/il-relogic/,
# FNA.dll -> probe/il-fna/.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
APP="${TERRARIA_APP:-$HOME/Library/Application Support/Steam/steamapps/common/Terraria/Terraria.app}"
EXE="$APP/Contents/Resources/Terraria.exe"; FNA="$APP/Contents/Resources/FNA.dll"
cd "$here/probe"; RL=host/Probe.app/Contents/Resources/ReLogic.dll
mkdir -p il-desktop il-relogic il-fna
d() { python3 -I tools/cil_probe.py "$EXE" il "$1" "$2" > "il-desktop/$3.il"; }
r() { python3 -I tools/cil_probe.py "$RL" il "$1" "$2" > "il-relogic/$3.il"; }
f() { python3 -I tools/cil_probe.py "$FNA" il "$1" "$2" > "il-fna/$3.il"; }
for m in Draw DrawText DrawButtons PrepareText PrepareInteractions PrepareVirtualKeyboard CanHoldConversation get_mouseTextColor \
         get_allowRichText OverrideChatTextWithShenanigans get_LocalPlayer Close .ctor; do d Terraria.GameContent.UI.NPCChatPanel $m NPCChatPanel.$m; done
for m in PrepareCache get_AmountOfLines get_TextLines; do d Terraria.GameContent.UI.TextDisplayCache $m TextDisplayCache.$m; done
for m in DrawNPCPortrait DrawNPCChatBottomRightItem GUIChatDraw GUIChatDrawInner DrawInterface_23_NPCSignsDialog DoNPCPortraitHop \
         get_UIScale set_UIScale get_UIScaleMax IsItDay; do d Terraria.Main $m Main.$m; done
for m in Initialize Register; do d Terraria.GameContent.NPCInteractions $m NPCInteractions.$m; done
for c in CloseChat GuideTip GuideReverseCrafting OldManCurse RequestHome ReportHappiness; do
  for m in Condition GetText Interact; do d $c $m $c.$m; done; done
d RequestHome get_ShowExclamation RequestHome.get_ShowExclamation; d Terraria.GameContent.NPCInteraction get_ShowExclamation NPCInteraction.get_ShowExclamation
d Terraria.NPC CanShowHomelessText NPC.CanShowHomelessText
for m in SetZoom_UI SetZoom_Scaled SetZoom_World SetZoom_Unscaled; do d Terraria.GameInput.PlayerInput $m PlayerInput.$m; done
for m in WordwrapString DrawBorderStringFourWay DrawNotificationIcon MultiplyRGBA EaseOutBounce BounceEaseOut Frame; do d Terraria.Utils $m Utils.$m; done
for m in GetStringSize DrawColorCodedStringWithShadow DrawColorCodedStringShadow DrawColorCodedString ParseMessage LayoutSnippets \
         MayNeedParsing .cctor; do d Terraria.UI.Chat.ChatManager $m ChatManager.$m; done
d "<LayoutSnippets>d__12" MoveNext ChatManager.LayoutSnippets.MoveNext
for m in GetDrawData .ctor; do d BasicNPCPortrait $m BasicNPCPortrait.$m; done
for m in GetDrawData GetFirstValidatedEntry .ctor; do d NPCPortraitSelector $m NPCPortraitSelector.$m; done
d Terraria.Initializers.AssetInitializer LoadFonts AssetInitializer.LoadFonts
r ReLogic.Graphics.DynamicSpriteFontReader Read Reader.Read; r ReLogic.Graphics.FontPage .ctor FontPage.ctor
for m in SetPages .ctor MeasureString CreateWrappedText InternalDraw InternalDrawFast GetCharacterData GetCharacterMetrics get_LineSpacing get_CharacterSpacing; do
  r ReLogic.Graphics.DynamicSpriteFont $m DynamicSpriteFont.$m; done
for m in .ctor CommitWorkingLine FinishPartialLine Append AppendWithHardBreaks Build; do r ReLogic.Text.WrappedTextBuilder $m WrappedTextBuilder.$m; done
for m in BreaksBetweenMostGlyphs IsIgnoredCharacter CanBreakBetween GetModeForCharacter ReadUntilBreakable .cctor; do
  r ReLogic.Text.StringReaderWrapExtension $m StringReaderWrapExtension.$m; done
r NonBreakingText .ctor NonBreakingText.ctor; r SpriteCharacterData ToGlyphMetric SpriteCharacterData.ToGlyphMetric
for m in get_KernedWidth get_KernedWidthOnNewLine FromKerningData .ctor; do r ReLogic.Text.GlyphMetrics $m GlyphMetrics.$m; done
r ReLogic.Content.AssetRepository Request AssetRepository.Request; r "ReLogic.Content.Asset\`1" get_Value Asset.get_Value
for m in Draw PushSprite CheckBegin; do f Microsoft.Xna.Framework.Graphics.SpriteBatch $m SpriteBatch.$m; done
f Microsoft.Xna.Framework.Color Lerp Color.Lerp; f Microsoft.Xna.Framework.Color .ctor Color.ctor; f Microsoft.Xna.Framework.MathHelper Lerp MathHelper.Lerp
shasum -a 256 "$EXE" "$APP/Contents/Resources/TerrariaServer.exe" "$FNA" "$RL" il-desktop/*.il il-relogic/*.il il-fna/*.il | sed "s|$APP/||" > ../il.SHA256SUMS
echo "wrote probe/il-desktop, il-relogic, il-fna and il.SHA256SUMS"
