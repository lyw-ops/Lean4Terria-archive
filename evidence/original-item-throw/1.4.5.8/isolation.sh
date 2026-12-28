#!/usr/bin/env bash
# Read-only checks: Steam install and seed42 copy unchanged, no file in the Steam install or the personal Terraria
# folder newer than this task's first IL dump, no OriginalItemThrow output in the shared build, and the repo changes
# limited to the new module files.
set -uo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
repo="$(cd "$here/../../.." && pwd)"
steam="$HOME/Library/Application Support/Steam/steamapps/common/Terraria"
mark="$here/il/Player.dropItemCheck.il"
echo "TerrariaServer.exe $(shasum -a 256 "$steam/Terraria.app/Contents/Resources/TerrariaServer.exe" | cut -d' ' -f1) (expect 513d8295…1eaa)"
echo "seed42 copy        $(shasum -a 256 "$here/harness/source/seed42_small.wld" | cut -d' ' -f1) (expect 910d73d8…5652)"
echo "host Probe.exe     $(shasum -a 256 "$here/harness/host/Probe.app/Contents/Resources/Probe.exe" | cut -d' ' -f1)"
echo "host HOME          $here/harness/home"
n1=$(find "$steam" -newer "$mark" -type f 2>/dev/null | wc -l | tr -d ' ')
n2=$(find "$HOME/Library/Application Support/Terraria" -newer "$mark" -type f 2>/dev/null | wc -l | tr -d ' ')
echo "files newer than the task start: Steam install $n1, ~/Library/Application Support/Terraria $n2 (expect 0, 0)"
echo "shared build OriginalItemThrow outputs: $(ls "$repo/.lake/build/lib/lean/Lean4Terria" 2>/dev/null | grep -c OriginalItemThrow) (expect 0)"
echo "repo entries for this task (git status):"
(cd "$repo" && git status --porcelain -- Lean4Terria/OriginalItemThrow.lean Lean4Terria/OriginalItemThrow)
