#!/usr/bin/env bash
# Vanilla 1.4.5.8 Guide crafting grid (NewCraftingUI, CraftingGridControl = 0) drawn headless through the private Mono
# host (no window, no GPU), then the replay cases.
#   capture.sh            re-capture (local Steam install, read only; under a minute) and rebuild cases/
#   capture.sh --replay   only rebuild cases/ from probe/work/gg.json, ggd.json
# Binaries are written only inside probe/: before anything is written, probe/tools/private_binary.py checks that the
# installed Terraria.exe / TerrariaServer.exe still hash to vanilla (and patch_fna.py: FNA.dll), and that every target is
# a regular, singly linked file whose resolved path lies inside probe/ and that shares no inode with a file of the Steam
# install. The Steam install and ~/Library/Application Support/Terraria are read only; both are checked again
# afterwards. The world and the host's *.save folders are private copies inside probe/, removed after each run.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
APP="${TERRARIA_APP:-$HOME/Library/Application Support/Steam/steamapps/common/Terraria/Terraria.app}"
cd "$here/probe"
if [ "${1:-}" != "--replay" ]; then
  real="$HOME/Library/Application Support/Terraria"
  res=host/Probe.app/Contents/Resources
  python3 -I tools/private_binary.py check                       # Steam install still vanilla (read only)
  touch work/.run-start
  for f in TerrariaServer.exe FNA.dll; do
    if [ -L "$res/$f" ] || [ ! -e "$res/$f" ]; then
      rm -f "$res/$f"                                             # removes a link only, never its target
      cp "$APP/Contents/Resources/$f" "$res/$f"; chmod u+w "$res/$f"
    fi
  done
  python3 -I tools/patch_loadnpc.py "$res/TerrariaServer.exe"     # guard + vanilla source check inside
  python3 -I tools/patch_fna.py "$res/FNA.dll"                    # guard + vanilla source check inside
  python3 -I tools/build_host.py "$res/Probe.exe"                 # guard inside
  python3 -I tools/private_binary.py check "$res/TerrariaServer.exe" "$res/FNA.dll" "$res/Probe.exe" "$res/ReLogic.dll" > work/private-binaries.txt
  python3 gg_sizes.py > /dev/null                                 # texture sizes from the XNB headers (read only)
  python3 gg_script.py work/script.json > /dev/null
  python3 gg_capture.py gg work/script.json > work/gg.log
  python3 gg_data.py ggd work/gg.json > work/ggd.log
  rm -rf ./*.save ./*.cmd.bin ./*.res.bin
  n=$(find "$real" -newer work/.run-start -type f 2>/dev/null | wc -l | tr -d ' ')
  echo "files under the real Terraria save directory newer than this capture: $n" | tee work/real-saves-check.txt
  python3 -I tools/private_binary.py check >> work/real-saves-check.txt && echo "Steam Terraria.exe / TerrariaServer.exe unchanged" | tee -a work/real-saves-check.txt
  sha=$(shasum -a 256 "$APP/Contents/Resources/FNA.dll" | cut -d' ' -f1)
  grep -q "$sha" tools/patch_fna.py && echo "Steam FNA.dll unchanged ($sha)" | tee -a work/real-saves-check.txt
fi
python3 -I gg_tolean.py work/gg.json work/ggd.json ../cases
