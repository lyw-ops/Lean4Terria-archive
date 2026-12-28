#!/bin/bash
# link_driver.sh BUILD DRIVER.lean OUTDIR : compile one driver against an existing private build's lib/objects
# (no new closure copy). Records hashes in OUTDIR/receipt.txt.
set -eu
P=~/.elan/toolchains/leanprover--lean4---v4.35.0
B=$(cd "$1" && pwd); D=$(cd "$(dirname "$2")" && pwd)/$(basename "$2"); mkdir "$3"; O=$(cd "$3" && pwd); N=$(basename "$2" .lean)
cp -c -p "$D" "$O/$N.lean"; cd "$O"
LEAN_PATH=$B/lib $P/bin/lean --root=. -o $N.olean -c $N.c $N.lean > build.log 2>&1
LEAN_CC=/usr/bin/clang $P/bin/leanc -O3 -c $N.c -o $N.o -mmacosx-version-min=15.0 >> build.log 2>&1
{ echo -o; echo $O/$N; echo $O/$N.o; grep '/ir/Lean4Terria/.*\.o$' $B/link.rsp; echo -L; echo $P/lib; echo -mmacosx-version-min=15.0; } > link.rsp
LEAN_CC=/usr/bin/clang $P/bin/leanc @link.rsp >> build.log 2>&1
{ echo "build $B receipt $(shasum -a 256 $B/receipt.json | cut -d' ' -f1)"; shasum -a 256 $N.lean $N.o $N link.rsp; } > receipt.txt
echo $O/$N
