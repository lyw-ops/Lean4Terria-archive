#!/usr/bin/env bash
# Re-disassemble the IL read for the resident text from the locally installed (read-only) Terraria 1.4.5.8 desktop
# Terraria.exe -> probe/il-desktop/ (il.SHA256SUMS lists the result).
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
APP="${TERRARIA_APP:-$HOME/Library/Application Support/Steam/steamapps/common/Terraria/Terraria.app}"
EXE="$APP/Contents/Resources/Terraria.exe"
cd "$here/probe"; rm -rf il-desktop; mkdir -p il-desktop
d() { python3 -I tools/cil_probe.py "$EXE" il "$1" "$2" > "il-desktop/$3.il"; }
for m in LoadLanguage LoadFilesForCulture GetLanguageFilesForCulture LoadLanguageFromFileTextJson UpdateTextValue \
         ProcessCopyCommandsInTexts "<ProcessCopyCommandsInTexts>b__25_0" LoadFromContentSources GetTextValue GetText Exists \
         SetLanguage; do d Terraria.Localization.LanguageManager "$m" "LanguageManager.$m"; done
d "<>c__DisplayClass20_0" "<GetLanguageFilesForCulture>b__0" LanguageManager.GetLanguageFilesForCulture.b0
for m in GetTextValue GetText Exists; do d Terraria.Localization.Language $m Language.$m; done
d Terraria.Utils ReadEmbeddedResource Utils.ReadEmbeddedResource
for m in .ctor SetValue get_Value get_UnformattedValue GetValueIfConditionsMet; do d Terraria.Localization.LocalizedText $m LocalizedText.$m; done
for m in .cctor .ctor TryCreate TryFormat CheckConditionsAndLoadArgs ToString; do d Terraria.Localization.VariableText $m VariableText.$m; done
d "<>c__DisplayClass9_0" "<TryCreate>b__0" VariableText.TryCreate.b0
for m in dialog InitGlobalSubstitutions GetGlobalSubstitution RegisterGlobalSubstitution; do d Terraria.Lang $m Lang.$m; done
for k in $(seq 0 64); do d "<>c" "<InitGlobalSubstitutions>b__23_$k" "Lang.substitution.$k"; done
d Terraria.NPC GetFirstNPCNameOrNull NPC.GetFirstNPCNameOrNull
d Terraria.NPC GetChat NPC.GetChat
d Terraria.Main HelpText Main.HelpText
d Terraria.Main .cctor Main.cctor
for m in .cctor Initialize Load Reset SetSelectedProfile get_CurrentProfile GenerateInputTag_ForCurrentGamemode \
         GenerateRawInputList LocalizeKey; do d Terraria.GameInput.PlayerInput $m PlayerInput.$m; done
cd il-desktop && shasum -a 256 *.il > "$here/il.SHA256SUMS"
echo "$(ls | wc -l | tr -d ' ') methods -> probe/il-desktop"
