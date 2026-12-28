#!/bin/bash
# 1.4.5.8 recipe catalog + available-recipe query: runtime export -> Lean data -> vanilla UpdateRecipeList captures ->
# Lean replay -> comparison.
#   usage: run.sh [--rebuild-host] [--no-vanilla] [--regen-lean-data] [scenario ...]
#   --regen-lean-data  rewrite Lean4Terria/OriginalRecipeCatalog/Data.lean from out/catalog.json (explicit step)
# Reads (never writes) the Steam install; the world is a private read-only copy (probe/work/seed42_recipes.wld), the
# character is a new in-memory Classic player; the host's HOME is probe/work/home. No real save is read or written.
# Builds only in replay/.lake (its own Lake package); the repository lakefile and .lake/build are not touched.
set -euo pipefail
cd "$(dirname "$0")"
P=probe
if [ "${1:-}" = "--rebuild-host" ]; then shift; rm -rf $P/host; fi
VANILLA=1; if [ "${1:-}" = "--no-vanilla" ]; then shift; VANILLA=0; fi
REGEN=0; if [ "${1:-}" = "--regen-lean-data" ]; then shift; REGEN=1; fi
if [ ! -e $P/host/Probe.app/Contents/Resources/Probe.exe ]; then
  bash $P/tools/setup_host.sh $P
fi
if [ ! -e $P/work/seed42_recipes.wld ]; then
  mkdir -p $P/work; cp ../../original-world/1.4.5.8-seed42/seed42_small.wld $P/work/seed42_recipes.wld; chmod 444 $P/work/seed42_recipes.wld
fi
mkdir -p out
if [ $VANILLA = 1 ]; then
  ( cd $P && python3 catalog_raw.py && python3 catalog.py )
  ( cd $P && python3 run_vanilla.py "$@" ) | tee out/run_vanilla.log
fi
[ $REGEN = 1 ] && ( cd $P && python3 gen_lean_data.py )
( cd replay && lake build >/dev/null && lake build SessionCheck >/dev/null && echo "SessionCheck: proposed State.vanillaRecipeIndices compiles" )
( cd $P && python3 compare.py "$@" )
( cd out && shasum -a 256 catalog.json raw/*.json vanilla/*.json > SHA256SUMS )
