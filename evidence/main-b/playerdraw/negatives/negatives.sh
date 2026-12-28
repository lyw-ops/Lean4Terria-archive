#!/bin/bash
# Context-wiring negatives: mutate OriginalPlayerDrawRuntime.lean only; everything else from ../build-d4 via a symlink mirror.
set -u
P=~/.elan/toolchains/leanprover--lean4---v4.35.0; REPO=~/Documents/ChatGPT/Lean4Terria
B=$(cd ../build-d4 && pwd); HERE=$(pwd); C=$REPO/.lake/original-player-armor-draw
mut() {
  local name=$1 old=$2 new=$3 m=OriginalPlayerDrawRuntime
  mkdir $name && cd $name && mkdir -p Lean4Terria lib/Lean4Terria
  cp -c -p $REPO/Lean4Terria/$m.lean Lean4Terria/$m.lean
  python3 -I - Lean4Terria/$m.lean "$old" "$new" <<'PY'
import sys; p=sys.argv[1]; s=open(p).read(); assert s.count(sys.argv[2])==1, "anchor"; open(p,"w").write(s.replace(sys.argv[2],sys.argv[3]))
PY
  (cd $B/lib/Lean4Terria && for f in *; do case $f in $m.olean|$m.ilean) ;; *) ln -s "$PWD/$f" "$HERE/$name/lib/Lean4Terria/$f";; esac; done)
  LEAN_PATH=$PWD/lib $P/bin/lean --root=. -o lib/Lean4Terria/$m.olean -c m.c Lean4Terria/$m.lean > build.log 2>&1 || { echo "$name build-failed"; cd ..; return; }
  LEAN_CC=/usr/bin/clang $P/bin/leanc -O3 -c m.c -o m.o -mmacosx-version-min=15.0 >> build.log 2>&1
  cp -c -p ../../PlayerDrawReplay.lean d.lean
  LEAN_PATH=$PWD/lib $P/bin/lean --root=. -c d.c d.lean >> build.log 2>&1 && LEAN_CC=/usr/bin/clang $P/bin/leanc -O3 -c d.c -o d.o -mmacosx-version-min=15.0 >> build.log 2>&1
  { echo -o; echo $PWD/exe; echo $PWD/d.o; echo $PWD/m.o; grep '/ir/Lean4Terria/.*\.o$' $B/build.log >/dev/null; ls $B/ir/Lean4Terria/*.o $B/ir/Lean4Terria/*/*.o | grep -v "/$m.o$"; echo -L; echo $P/lib; echo -mmacosx-version-min=15.0; } > link.rsp
  LEAN_CC=/usr/bin/clang $P/bin/leanc @link.rsp >> build.log 2>&1 || { echo "$name link-failed"; cd ..; return; }
  local st=SURVIVED
  for c in mono-arm64-4kx0y80o mono-arm64-ein8tnn9 mono-arm64-q_pszkae; do ./exe $C/$c/corpus.txt 1 > run-$c.log 2>&1 || st=detected; done
  echo "$name $st src=$(shasum -a 256 Lean4Terria/$m.lean | cut -c1-16) exe=$(shasum -a 256 exe | cut -c1-12) | $(grep -h -E 'TOTAL|MISMATCH' run-*.log | tr '\n' ';')"
  rm -f *.c; cd ..
}
mut hides-head-from-skin-color '    hidesHead := Tables.hidesHead, facePreventHairDraw' '    hidesHead := Tables.useSkinColor, facePreventHairDraw'
mut offsets-xy-swapped 'Tables.offsetsPlayerHeadgearBits.map fun (x, y) => ⟨Float32.ofBits x, Float32.ofBits y⟩' 'Tables.offsetsPlayerHeadgearBits.map fun (x, y) => ⟨Float32.ofBits y, Float32.ofBits x⟩'
mut counts-rotated '  { screenPosition, gameMenu := false, globalBrightness := rt.globalBrightness, light := lightOf rt
    offsetsPlayerHeadgear, headCount := h, bodyCount := b, legsCount := l' '  { screenPosition, gameMenu := false, globalBrightness := rt.globalBrightness, light := lightOf rt
    offsetsPlayerHeadgear, headCount := b, bodyCount := l, legsCount := h'
mut unknown-items-not-guarded '  if let some t := (equipmentItems e).find? fun t => (itemSlots? t).isNone then' '  if let some t := (equipmentItems e).find? fun _ => false then'
