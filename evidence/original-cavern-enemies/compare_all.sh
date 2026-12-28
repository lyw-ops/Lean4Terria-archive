#!/bin/bash
# For every corpus: legacy .NET 8 x86_64 vs Mono x86_64, then Mono x86_64 vs Mono arm64. Output: runs-arm/compare-all.log
cd "$(dirname "$0")"
legacy() { case $1 in bat-mixed) echo 2x5zce8o;; bat-flight) echo g0w7cfdn;; bat-loot) echo iqmethh0;; granite-natural) echo 0xwqjwxz;; granite-mixed) echo 6s24x0bx;; granite-flight) echo s1mhfl0u;; granite-loot) echo m8idl6dd;; granite-expert) echo z2_bf7sh;; granite-focus) echo gtegmpz8;; esac; }
for n in ${@:-bat-mixed bat-flight bat-loot granite-natural granite-mixed granite-flight granite-loot granite-expert granite-focus}; do
  X=$(ls -d captures/$n-x86_64-* 2>/dev/null | tail -1); A=$(ls -d captures/$n-arm64-* 2>/dev/null | tail -1)
  echo "=== $n: legacy capture-$(legacy $n) (.NET 8 x86_64) vs Mono x86_64 ($X)"; python3 -I compare_corpora.py capture-$(legacy $n)/native.json $X/native.json
  echo "=== $n: Mono x86_64 vs Mono arm64 ($A)"; python3 -I compare_corpora.py $X/native.json $A/native.json
done
