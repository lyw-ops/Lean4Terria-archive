#!/usr/bin/env bash
# Vanilla crafting-grid frames with special-icon materials in the guide slot (probe/cp_specials.py) -> cases/specials/.
# Guards as capture.sh; the grid round's probe/work/gg_lang.json (rewritten by gg_data.py) is restored.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
APP="${TERRARIA_APP:-$HOME/Library/Application Support/Steam/steamapps/common/Terraria/Terraria.app}"
real="$HOME/Library/Application Support/Terraria"
cd "$here"; mkdir -p work cases/specials
( cd ../probe && python3 -I tools/private_binary.py check ) > work/specials-guards-before.txt
shasum -a 256 "$APP/Contents/Resources/Terraria.exe" "$APP/Contents/Resources/TerrariaServer.exe" "$APP/Contents/Resources/FNA.dll" > work/specials-steam-sha-before.txt
touch work/.specials-run-start
cp ../probe/work/gg_lang.json work/gg_lang.grid-round.json
python3 probe/cp_specials.py capture
python3 probe/cp_specials.py data
cp work/gg_lang.grid-round.json ../probe/work/gg_lang.json
mv ../probe/work/cpsp.json ../probe/work/cpspd.json work/
python3 -I probe/cp_grid_tolean.py work/cpsp.json work/cpspd.json cases/specials
python3 -I - work/cpsp.json cases/specials/states.txt <<'PY'
import json, sys, struct
d = json.load(open(sys.argv[1])); b = lambda x: struct.unpack("<I", struct.pack("<f", x))[0]
L = ["state %d %d %d %d %d %d %d %d" % (k, s["discoR"], s["discoG"], s["discoB"], s["gFade"], b(s["essScale"]), s["misc"], b(s["gt"]))
     for k, s in enumerate(d["states"])]
L += ["at %d %d" % (e["before"], e["state"]) for e in d["events"] if e["kind"] == "state"]
open(sys.argv[2], "w").write("\n".join(L) + "\n")
PY
rm -rf ../probe/cp*.save ../probe/cp*.cmd.bin ../probe/cp*.res*.bin; rm -f ../probe/work/cp*.wld
shasum -a 256 "$APP/Contents/Resources/Terraria.exe" "$APP/Contents/Resources/TerrariaServer.exe" "$APP/Contents/Resources/FNA.dll" > work/specials-steam-sha-after.txt
cmp work/specials-steam-sha-before.txt work/specials-steam-sha-after.txt && echo "Steam Terraria.exe / TerrariaServer.exe / FNA.dll unchanged" | tee work/specials-real-saves-check.txt
echo "files under the real Terraria save directory newer than this capture: $(find "$real" -newer work/.specials-run-start -type f 2>/dev/null | wc -l | tr -d ' ')" | tee -a work/specials-real-saves-check.txt
