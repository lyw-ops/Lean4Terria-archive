#!/bin/bash
# Adapter negatives: mutate only OriginalPlayerActions.lean; every other module's olean/object is reused from
# ../build-a1 through a symlink mirror (no extra closure copies; disk is nearly full). Usage: negatives.sh
set -u
P=~/.elan/toolchains/leanprover--lean4---v4.35.0
REPO=~/Documents/ChatGPT/Lean4Terria
A=$(cd .. && pwd)
SRC=$REPO/Lean4Terria/OriginalPlayerActions.lean
mut() { # name old new driver corpus...
  local name=$1 old=$2 new=$3 drv=$4; shift 4
  mkdir $name && cd $name
  python3 -I - "$SRC" "$old" "$new" <<'PY'
import sys; s=open(sys.argv[1]).read(); assert s.count(sys.argv[2])==1, "anchor"; __import__("os").makedirs("Lean4Terria"); open("Lean4Terria/OriginalPlayerActions.lean","x").write(s.replace(sys.argv[2],sys.argv[3]))
PY
  mkdir -p lib/Lean4Terria && (cd $A/build-a1/lib/Lean4Terria && for f in *; do [ "$f" = OriginalPlayerActions.olean ] || [ "$f" = OriginalPlayerActions.ilean ] || ln -s "$PWD/$f" "$OLDPWD/lib/Lean4Terria/$f"; done)
  LEAN_PATH=$PWD/lib $P/bin/lean --root=. -o lib/Lean4Terria/OriginalPlayerActions.olean -c pa.c Lean4Terria/OriginalPlayerActions.lean > build.log 2>&1 || { echo "$name build-failed"; cd ..; return; }
  cp -c -p $A/$drv drv.lean
  LEAN_PATH=$PWD/lib $P/bin/lean --root=. -c drv.c drv.lean >> build.log 2>&1 || { echo "$name driver-build-failed"; cd ..; return; }
  LEAN_CC=/usr/bin/clang $P/bin/leanc -O3 -c pa.c -o pa.o -mmacosx-version-min=15.0 >> build.log 2>&1
  LEAN_CC=/usr/bin/clang $P/bin/leanc -O3 -c drv.c -o drv.o -mmacosx-version-min=15.0 >> build.log 2>&1
  { echo -o; echo $PWD/exe; echo $PWD/drv.o; echo $PWD/pa.o; grep '\.o$' $A/build-a1/link.rsp | grep -v -e ActionsMiningReplay.o -e '/OriginalPlayerActions.o'; echo -L; echo $P/lib; echo -mmacosx-version-min=15.0; } > link.rsp
  LEAN_CC=/usr/bin/clang $P/bin/leanc @link.rsp >> build.log 2>&1 || { echo "$name link-failed"; cd ..; return; }
  local status=SURVIVED
  for c in "$@"; do (cd $REPO && $A/negatives/$name/exe $c) > run-$(basename $c).log 2>&1 || status=detected; done
  echo "$name $status $(shasum -a 256 Lean4Terria/OriginalPlayerActions.lean | cut -c1-16) $(shasum -a 256 exe | cut -c1-16) $(tail -1 run-*.log | tr '\n' ' ' | cut -c1-200)"
  rm -f pa.c drv.c
  cd ..
}
M=$REPO/.lake/original-mining-tools/replay
H=$REPO/.lake/original-healing-potions/potion-4drevte5/native.json
mut tooltime-before-decrement 'toolTime := timing.itemTime' 'toolTime := input.timing.itemTime' ActionsMiningReplay.lean $M/replay-input.json $M/replay-input-goodworld.json
mut itemtime-store-sets-max '| some t => { timing with itemTime := t }' '| some t => timing.setTime t' ActionsMiningReplay.lean $M/replay-input.json $M/replay-input-goodworld.json
mut release-from-entry-timing 'controlUseItem := input.held, releaseUseItem := !input.held' 'controlUseItem := input.held, releaseUseItem := input.held' ActionsMiningReplay.lean $M/replay-input.json $M/replay-input-goodworld.json
mut gold-dispatches-iron '| 3521 => .pickaxe OriginalMiningTools.goldPickaxe' '| 3521 => .pickaxe OriginalMiningTools.ironPickaxe' ActionsMiningReplay.lean $M/replay-input.json $M/replay-input-goodworld.json
mut heal-not-latched '    keys := { keys with releaseQuickHeal := false }' '    keys := keys' ActionsPotionReplay.lean $H
mut mana-gate-reads-heal-release '    if keys.releaseQuickMana then' '    if keys.releaseQuickHeal then' ActionsPotionReplay.lean $H
