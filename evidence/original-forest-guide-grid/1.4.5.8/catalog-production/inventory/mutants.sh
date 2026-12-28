#!/usr/bin/env bash
# Negative controls: mutated copies of OriginalInventoryItemDrawing.lean, each built privately and replayed; every one
# must report differences. -> negative-control.txt
set -uo pipefail
here="$(cd "$(dirname "$0")" && pwd)"; cp="$(cd "$here/.." && pwd)"; repo="$(cd "$cp/../../../.." && pwd)"
src="$repo/Lean4Terria/OriginalInventoryItemDrawing.lean"
mkdir -p "$here/mutant"; : > "$here/negative-control.txt"
run() {
  name=$1; from=$2; to=$3; d="$here/mutant/$name"; mkdir -p "$d"
  python3 -I - "$src" "$d/src.lean" "$from" "$to" <<'PY'
import sys
s = open(sys.argv[1]).read(); a, b = sys.argv[3], sys.argv[4]
assert s.count(a) == 1, a
open(sys.argv[2], "w").write(s.replace(a, b))
PY
  diff -u "$src" "$d/src.lean" > "$d/mutation.diff"
  INVENTORY_SRC="$d/src.lean" BUILD="$d/build" RESULTS="$d/results.txt" "$here/replay.sh" > /dev/null 2>&1
  rm -rf "$d/build"
  echo "$name: $(grep -c 'first difference' "$d/results.txt") difference reports; $(grep '^TOTAL' "$d/results.txt")" >> "$here/negative-control.txt"
}
run coin-whole-strip '  let fh := th / 8' '  let fh := th'
run hotbar-light-ignored 'let light := if d.light != transparent then d.light else white' 'let light := white'
run coin-spin-frame-full 'coinAnimFrame := e.spinAnimFrame / 2' 'coinAnimFrame := e.spinAnimFrame % 8'
run coin-jump-hold-11 'e := { e with jumpAnimHold := jumpAnimHoldTime }' 'e := { e with jumpAnimHold := 11 }'
run coin-no-fade-out 'e := { e with fadeItemType := if type == 0 && e.drawActive != 0 && commonCoins.contains e.type then e.type else 0 }' 'e := { e with fadeItemType := 0 }'
run stack-text-x-11 '(toString stack) (d.x + 10 * scale)' '(toString stack) (d.x + 11 * scale)'
run ammo-count-by-type 'count ← sumWhere fun s => do return (← defOf s.type).ammo == item.useAmmo' 'count ← sumWhere fun s => pure ((s.type : Int) == item.useAmmo)'
run cooldown-only-when-delayed '      if potionTypes.contains type then' '      if potionTypes.contains type && d.player.potionDelay > 0 then'
run selected-number-opaque 'if selected then { white with a := 200 }' 'if selected then white'
run empty-hotbar-number 'if d.context == 0 && d.slot < 10 then' 'if (d.context == 0 || (d.context == 13 && d.item.isNone)) && d.slot < 10 then'
cat "$here/negative-control.txt"
