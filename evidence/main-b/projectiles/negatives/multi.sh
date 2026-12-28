#!/bin/bash
# rerun existing pool mutants (their own compiled OriginalProjectiles/PlayerActions objects) on the native multi-arrow corpora
set -u
P=~/.elan/toolchains/leanprover--lean4---v4.35.0; B=$(cd ../build-p3 && pwd)
A=$(cd ../harness && ls -td mono-arm64-* | head -1); X=$(cd ../harness && ls -td mono-x86_64-* | head -1)
for name in "$@"; do
  cd $name; d=MultiPoolReplay; cp -c -p ../../$d.lean $d.lean
  LEAN_PATH=$PWD/lib $P/bin/lean --root=. -c $d.c $d.lean >> build.log 2>&1 && LEAN_CC=/usr/bin/clang $P/bin/leanc -O3 -c $d.c -o $d.o -mmacosx-version-min=15.0 >> build.log 2>&1
  { echo -o; echo $PWD/$d; echo $PWD/$d.o; echo $PWD/OriginalProjectiles.o; echo $PWD/OriginalPlayerActions.o;
    grep '/ir/Lean4Terria/.*\.o$' $B/link.rsp | grep -v -e '/OriginalProjectiles.o' -e '/OriginalPlayerActions.o'; echo -L; echo $P/lib; echo -mmacosx-version-min=15.0; } > $d.rsp
  LEAN_CC=/usr/bin/clang $P/bin/leanc @$d.rsp >> build.log 2>&1 || { echo "$name multi link-failed"; cd ..; continue; }
  st=SURVIVED
  ./$d ../../harness/$A/native.json > run-multi-arm64.log 2>&1 || st=detected
  ./$d ../../harness/$X/native.json > run-multi-x86_64.log 2>&1 || st=detected
  echo "$name multi=$st exe=$(shasum -a 256 $d | cut -c1-12) | $(tail -qn1 run-multi-*.log | cut -c1-110 | tr '\n' ';')"
  rm -f *.c; cd ..
done
