#!/usr/bin/env bash
set -euo pipefail
d="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$d/../.."
steam="$HOME/Library/Application Support/Steam/steamapps/common"
terraria="$steam/Terraria/Terraria.app/Contents/Resources"
tm="$steam/tModLoader"
dotnet="$tm/dotnet/dotnet"
runtime="$tm/dotnet/shared/Microsoft.NETCore.App/8.0.0"
p="$PWD/.lake/original-forest-spawn/1.4.5.8/probe/tools"
mkdir -p "$d/runtime" "$d/compiler" "$d/toolchain"
if [[ ! -f "$d/toolchain/tasks/netcore/bincore/csc.dll" ]]; then
  curl -fLsS --connect-timeout 8 --max-time 75 'https://api.nuget.org/v3-flatcontainer/microsoft.net.compilers.toolset/4.12.0/microsoft.net.compilers.toolset.4.12.0.nupkg' -o "$d/toolchain/compiler.nupkg"
  unzip -q -o "$d/toolchain/compiler.nupkg" 'tasks/netcore/bincore/*' -d "$d/toolchain"
fi
csc="$d/toolchain/tasks/netcore/bincore/csc.dll"
ln -sf "$terraria/Terraria.exe" "$d/runtime/Terraria.exe"
cp "$tm/Libraries/mono.cecil/0.11.6/lib/netstandard2.0/Mono.Cecil.dll" "$d/compiler/"
PYTHONPATH="$p" python3 -B - "$terraria/Terraria.exe" "$d/runtime" <<'PY'
from clr_meta import Meta
from pathlib import Path
import sys
meta = Meta(sys.argv[1])
for name, _, impl in meta.resources():
    if name.lower().endswith(".dll") and impl == 0:
        name_parts = name.split(".")
        short = ".".join(name_parts[-2:])
        short = {"CF.dll":"Ionic.Zip.CF.dll","Json.dll":"Newtonsoft.Json.dll",
                 "NET.dll":"Steamworks.NET.dll","Net.dll":"RailSDK.Net.dll"}.get(short,short)
        (Path(sys.argv[2])/short).write_bytes(meta.resource_bytes(name))
PY
refs=()
for f in "$runtime"/*.dll; do refs+=("-r:$f"); done
"$dotnet" "$csc" -nologo -noconfig -nostdlib -debug:portable -target:exe -out:"$d/runtime/Probe.dll" "${refs[@]}" -r:"$terraria/FNA.dll" "$d/Probe.cs"
"$dotnet" "$csc" -nologo -noconfig -nostdlib -target:exe -out:"$d/compiler/PatchDraw.dll" "${refs[@]}" -r:"$d/compiler/Mono.Cecil.dll" "$d/PatchDraw.cs"
for f in "$d/runtime/Probe" "$d/compiler/PatchDraw"; do
  printf '%s\n' '{"runtimeOptions":{"tfm":"net8.0","framework":{"name":"Microsoft.NETCore.App","version":"8.0.0"}}}' > "$f.runtimeconfig.json"
done
"$dotnet" "$d/compiler/PatchDraw.dll" "$terraria/FNA.dll" "$d/runtime/Probe.dll" "$d/runtime/FNA.dll"
python3 -B "$p/xnb_size.py" Backgrounds/Ambience/AirBalloons_Large Backgrounds/Ambience/AirBalloons_Small Backgrounds/Ambience/ButterflySwarm1 Backgrounds/Ambience/ButterflySwarm2 Backgrounds/Ambience/BirdsVShape > "$d/xnb.txt"
if (( $# == 0 )); then
  set -- balloon-natural balloon-rain balloon-conflict balloon-menu balloon-reuse butterflies-natural butterflies-night birds-v-production birds-v-eclipse
fi
birds_capture="$d/birds-weather/birds-v-replay.json"
for case_name in "$@"; do
  if [[ "$case_name" == birds-v-* && ! -s "$birds_capture" ]]; then
    python3 -B "$d/capture_birds_weather.py"
    break
  fi
done
"$dotnet" "$d/runtime/Probe.dll" "$d/xnb.txt" "$d/native.json" "$birds_capture" "$@"
