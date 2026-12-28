#!/usr/bin/env bash
set -euo pipefail
fixture="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$fixture/../.."
sky="$PWD/.lake/original-forest-sky"
production="$PWD/.lake/forest-desktop-integration/ambience-native/desktop-ambience-20261117"
tools="$PWD/.lake/original-forest-spawn/1.4.5.8/probe/tools"
steam="$HOME/Library/Application Support/Steam/steamapps/common"
terraria="$steam/Terraria/Terraria.app/Contents/Resources"
tm="$steam/tModLoader"
dotnet="$tm/dotnet/dotnet"
csc="$sky/toolchain/tasks/netcore/bincore/csc.dll"
runtime="$tm/dotnet/shared/Microsoft.NETCore.App/8.0.0"

mkdir -p "$fixture/runtime"
ln -sf "$terraria/Terraria.exe" "$fixture/runtime/Terraria.exe"
for assembly in "$sky/runtime/"*.dll; do
  case "$(basename "$assembly")" in
    FNA.dll|Probe.dll) continue ;;
  esac
  cp "$assembly" "$fixture/runtime/"
done
refs=()
for assembly in "$runtime/"*.dll; do refs+=("-r:$assembly"); done
"$dotnet" "$csc" -nologo -noconfig -nostdlib -debug:portable -target:exe \
  -out:"$fixture/runtime/Probe.dll" "${refs[@]}" -r:"$terraria/FNA.dll" "$fixture/Probe.cs"
cp "$sky/runtime/Probe.runtimeconfig.json" "$fixture/runtime/"
"$dotnet" "$sky/compiler/PatchDraw.dll" "$terraria/FNA.dll" "$fixture/runtime/Probe.dll" "$fixture/runtime/FNA.dll"
python3 -B "$tools/xnb_size.py" Backgrounds/Ambience/BirdsVShape > "$fixture/xnb.txt"
lake env lean --run "$fixture/ReadHeader.lean" "$production.wld" "$fixture/header.txt"
"$dotnet" "$fixture/runtime/Probe.dll" "$fixture/native.json" "$fixture/xnb.txt" "$production.json" "$fixture/header.txt"
