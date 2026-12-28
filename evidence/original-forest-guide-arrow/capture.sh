#!/usr/bin/env bash
set -euo pipefail
fixture="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$fixture/../.."
sky="$PWD/.lake/original-forest-sky"
probe_tools="$PWD/.lake/original-forest-spawn/1.4.5.8/probe/tools"
steam="$HOME/Library/Application Support/Steam/steamapps/common"
terraria="$steam/Terraria/Terraria.app/Contents/Resources"
tm="$steam/tModLoader"
dotnet="$tm/dotnet/dotnet"
csc="$sky/toolchain/tasks/netcore/bincore/csc.dll"
runtime="$tm/dotnet/shared/Microsoft.NETCore.App/8.0.0"
mkdir -p "$fixture/runtime" "$fixture/compiler"
for assembly in "$sky/runtime/"*.dll; do
  case "$(basename "$assembly")" in
    FNA.dll|Probe.dll) continue ;;
  esac
  cp "$assembly" "$fixture/runtime/"
done
cp "$sky/compiler/Mono.Cecil.dll" "$fixture/compiler/"
cp "$sky/compiler/PatchDraw.runtimeconfig.json" "$fixture/compiler/Patch.runtimeconfig.json"
cp "$sky/runtime/Probe.runtimeconfig.json" "$fixture/runtime/"
refs=()
for assembly in "$runtime/"*.dll; do refs+=("-r:$assembly"); done
"$dotnet" "$csc" -nologo -noconfig -nostdlib -debug:portable -target:exe -out:"$fixture/runtime/Probe.dll" \
  "${refs[@]}" -r:"$terraria/FNA.dll" "$fixture/Probe.cs"
"$dotnet" "$csc" -nologo -noconfig -nostdlib -target:exe -out:"$fixture/compiler/Patch.dll" \
  "${refs[@]}" -r:"$fixture/compiler/Mono.Cecil.dll" "$fixture/Patch.cs"
"$dotnet" "$fixture/compiler/Patch.dll" "$terraria/Terraria.exe" "$fixture/runtime/Probe.dll" \
  "$fixture/runtime/observed-Terraria.exe" "$terraria/FNA.dll" "$fixture/runtime/FNA.dll"
mv -f "$fixture/runtime/observed-Terraria.exe" "$fixture/runtime/Terraria.exe"
python3 -B "$probe_tools/xnb_size.py" NPC_22 Projectile_1 > "$fixture/xnb.txt"
"$dotnet" "$fixture/runtime/Probe.dll" "$fixture/native.json" "$fixture/xnb.txt" "$@"
