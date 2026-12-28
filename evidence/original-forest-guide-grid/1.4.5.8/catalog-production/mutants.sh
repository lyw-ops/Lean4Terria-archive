#!/usr/bin/env bash
# Negative controls: build mutated copies of OriginalForestGuideCraftGridCatalog.lean and replay each; every one must
# report differences. -> negative-control.txt
set -uo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
repo="$(cd "$here/../../../.." && pwd)"
APP="${TERRARIA_APP:-$HOME/Library/Application Support/Steam/steamapps/common/Terraria/Terraria.app}"
src="$repo/Lean4Terria/OriginalForestGuideCraftGridCatalog.lean"
mkdir -p "$here/mutant"; : > "$here/negative-control.txt"
run() {
  name=$1; from=$2; to=$3
  d="$here/mutant/$name"; mkdir -p "$d"
  python3 -I - "$src" "$d/Catalog.lean" "$from" "$to" <<'PY'
import sys
s = open(sys.argv[1]).read(); a, b = sys.argv[3], sys.argv[4]
assert s.count(a) == 1, a
open(sys.argv[2], "w").write(s.replace(a, b))
PY
  diff -u "$src" "$d/Catalog.lean" > "$d/mutation.diff"
  CATALOG_SRC="$d/Catalog.lean" "$here/build.sh" "$d/build" > "$d/build.log" 2>&1 || { echo "$name: build failed" >> "$here/negative-control.txt"; return; }
  ( cd "$repo"; LEAN_PATH="$d/build/lib:$(lake env printenv LEAN_PATH)" lean --run "$here/replay/Catalog.lean" \
      "$APP/Contents/Resources/Terraria.exe" "$here/cases" "$here/cases/grid/fonts" > "$d/results.txt" 2>&1 )
  rm -rf "$d/build"
  total=$(grep TOTAL "$d/results.txt" || grep -m1 '^build:' "$d/results.txt" | sed 's/^/replay stopped at /')
  echo "$name: $(grep -c 'first difference' "$d/results.txt") difference reports, $total" >> "$here/negative-control.txt"
}
run missing-tooltip-key-shown 'if let some key := it.tipKey.filter dict.exists then' 'if let some key := it.tipKey then'
run no-texture-copy-load '  match d.textureCopy[t]? with' '  match (none : Option Nat) with'
run altar-ignores-crimson 'let style := if t == 26 then (if env.crimson then 1 else 0) else 0' 'let style := 0'
run no-setdefaults-redirect '  let t := d.redirect.getD t t' '  let t := t'
run animation-no-pingpong 'let limit := if a.pingPong then a.count * 2 - 2 else a.count' 'let limit := a.count'
run knockback-tier-shift 'else if kb ≤ 3 then 16' 'else if kb < 3 then 16'
cat "$here/negative-control.txt"
