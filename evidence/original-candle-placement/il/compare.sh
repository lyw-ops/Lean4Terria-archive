#!/bin/bash
# Compare the IL of every dumped method between the installed desktop Terraria.exe and TerrariaServer.exe (the host).
# Metadata tokens, MethodDef numbers and RVAs differ between the assemblies and are masked.
cd "$(dirname "$0")"
R="$HOME/Library/Application Support/Steam/steamapps/common/Terraria/Terraria.app/Contents/Resources"
ILP=../../original-item-sorting/1.4.5.8/harness/ilp.sh
norm() { sed -E 's/\(MethodDef [0-9]+, RVA 0x[0-9a-f]+\)//; s/tok:[0-9a-f]+/tok/g'; }
: > desktop-vs-server.txt
for f in Terraria.*.il TileObjectData.*.il TileReachCheckSettings.*.il SmartCursorHelper.*.il; do
  base=${f%.il}; t=${base%.*}; m=${base##*.}; t=${t#Terraria.}
  case "$base" in TileReachCheckSettings.cctor) m=.cctor; t=TileReachCheckSettings;; esac
  a=$(TERRARIA_EXE="$R/Terraria.exe" bash $ILP il "$t" "$m" 2>&1 | norm | shasum -a 256 | cut -c1-16)
  b=$(TERRARIA_EXE="$R/TerrariaServer.exe" bash $ILP il "$t" "$m" 2>&1 | norm | shasum -a 256 | cut -c1-16)
  n=$(TERRARIA_EXE="$R/Terraria.exe" bash $ILP il "$t" "$m" 2>&1 | wc -l | tr -d ' ')
  if [ "$a" = "$b" ]; then echo "same      $t::$m lines=$n $a" >> desktop-vs-server.txt; else echo "DIFFERENT $t::$m lines=$n $a $b" >> desktop-vs-server.txt; fi
done
grep -c '^same' desktop-vs-server.txt; grep '^DIFFERENT' desktop-vs-server.txt
