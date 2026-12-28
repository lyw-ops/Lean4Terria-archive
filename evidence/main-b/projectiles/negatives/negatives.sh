#!/bin/bash
# Pool negatives: mutate OriginalProjectiles.lean (or OriginalPlayerActions.lean), recompile it and its dependents
# (PlayerActions) against a symlink mirror of ../build-p3/lib, relink both drivers, run all four native corpora.
set -u
P=~/.elan/toolchains/leanprover--lean4---v4.35.0; REPO=~/Documents/ChatGPT/Lean4Terria
B=$(cd ../build-p3 && pwd); HERE=$(pwd)
mut() { # name module old new
  local name=$1 mod=$2 old=$3 new=$4
  mkdir $name && cd $name && mkdir -p Lean4Terria lib/Lean4Terria
  for m in OriginalProjectiles OriginalPlayerActions; do cp -c -p $REPO/Lean4Terria/$m.lean Lean4Terria/$m.lean; done
  python3 -I - Lean4Terria/$mod.lean "$old" "$new" <<'PY'
import sys; p=sys.argv[1]; s=open(p).read(); assert s.count(sys.argv[2])==1, "anchor"; open(p,"w").write(s.replace(sys.argv[2],sys.argv[3]))
PY
  (cd $B/lib/Lean4Terria && for f in *; do case $f in OriginalProjectiles.*|OriginalPlayerActions.*) ;; *) ln -s "$PWD/$f" "$HERE/$name/lib/Lean4Terria/$f";; esac; done)
  for m in OriginalProjectiles OriginalPlayerActions; do
    LEAN_PATH=$PWD/lib $P/bin/lean --root=. -o lib/Lean4Terria/$m.olean -c $m.c Lean4Terria/$m.lean >> build.log 2>&1 || { echo "$name build-failed"; cd ..; return; }
    LEAN_CC=/usr/bin/clang $P/bin/leanc -O3 -c $m.c -o $m.o -mmacosx-version-min=15.0 >> build.log 2>&1
  done
  local st=SURVIVED out=""
  for d in PoolBowReplay PoolArrowsReplay; do
    cp -c -p ../../$d.lean $d.lean
    LEAN_PATH=$PWD/lib $P/bin/lean --root=. -c $d.c $d.lean >> build.log 2>&1 && LEAN_CC=/usr/bin/clang $P/bin/leanc -O3 -c $d.c -o $d.o -mmacosx-version-min=15.0 >> build.log 2>&1
    { echo -o; echo $PWD/$d; echo $PWD/$d.o; echo $PWD/OriginalProjectiles.o; echo $PWD/OriginalPlayerActions.o;
      grep '/ir/Lean4Terria/.*\.o$' $B/link.rsp | grep -v -e '/OriginalProjectiles.o' -e '/OriginalPlayerActions.o'; echo -L; echo $P/lib; echo -mmacosx-version-min=15.0; } > $d.rsp
    LEAN_CC=/usr/bin/clang $P/bin/leanc @$d.rsp >> build.log 2>&1 || { echo "$name link-failed $d"; cd ..; return; }
  done
  for c in $REPO/.lake/original-bow-use/mono-arm64-2yowc7nq/native.json $REPO/.lake/original-bow-use/mono-x86_64-_4dijmjp/native.json; do
    (cd $REPO/.lake/original-bow-use && $HERE/$name/PoolBowReplay $c) > run-bow-$(basename $(dirname $c)).log 2>&1 || st=detected; done
  for c in $REPO/.lake/original-player-arrows/mono-arm64-6y__ycee/native.json $REPO/.lake/original-player-arrows/mono-x86_64-c9n8x8sf/native.json; do
    (cd $REPO/.lake/original-player-arrows && $HERE/$name/PoolArrowsReplay $c) > run-arrows-$(basename $(dirname $c)).log 2>&1 || st=detected; done
  echo "$name $st src=$(shasum -a 256 Lean4Terria/$mod.lean | cut -c1-16) bow=$(shasum -a 256 PoolBowReplay | cut -c1-12) arrows=$(shasum -a 256 PoolArrowsReplay | cut -c1-12) | $(tail -qn1 run-*.log | cut -c1-90 | tr '\n' ';')"
  rm -f *.c; cd ..
}
mut unowned-spawn-not-allocated OriginalPlayerActions '      let (pool, _) := pool.newUnowned myPlayer s.projectileType 1200' '      let pool := pool'
mut generation-not-stored OriginalProjectiles '({ slots := p.slots.set! slot (some (make slot key)), generations := p.generations.set! slot gen }, slot, key)' '({ slots := p.slots.set! slot (some (make slot key)), generations := p.generations }, slot, key)'
mut key-from-raw-counter OriginalProjectiles 'let (key, gen) := OriginalPlayerArrows.nextKey myPlayer slot (p.generations.getD slot 0)' 'let (key, gen) := OriginalPlayerArrows.nextKey myPlayer slot (p.generations.getD slot 0 + 0)'
mut arrow-counts-net-important OriginalProjectiles '| .woodenArrow a => { active := a.active, netImportant := false, timeLeft := a.timeLeft }' '| .woodenArrow a => { active := a.active, netImportant := true, timeLeft := a.timeLeft }'
mut update-descending OriginalProjectiles '  for i in [:OriginalPlayerArrows.maxProjectiles] do' '  for i in (List.range OriginalPlayerArrows.maxProjectiles).reverse do'
mut text-not-threaded OriginalProjectiles 'random := s.random; dustPool := s.dustPool; text := s.text' 'random := s.random; dustPool := s.dustPool'
