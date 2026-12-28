#!/usr/bin/env bash
set -euo pipefail
here="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
repo="$(cd -- "$here/../../.." && pwd -P)"
build="$(mktemp -d "$here/lean-build.XXXXXXXX")"
python3 -B -I - "$repo" "$build" <<'PY'
from pathlib import Path
import sys
repo,build=map(Path,sys.argv[1:]);cache=repo/'.lake/build/lib/lean/Lean4Terria'
changed={'OriginalPlayerLiquidHealth','OriginalCursedSkull','OriginalCombat','OriginalForest','OriginalSession','OriginalSkeletronPresentation'}
imports={}
def deps(name):
 if name not in imports:
  source=repo/'Lean4Terria'/(name+'.lean')
  imports[name]=[line.split()[1].removeprefix('Lean4Terria.').replace('.','/') for line in source.read_text().splitlines() if line.startswith('import Lean4Terria.')]
 return imports[name]
order=[];seen=set();dirty={}
def visit(name):
 if name in seen:return dirty[name]
 seen.add(name);follows=[visit(n) for n in deps(name)];dirty[name]=name in changed or any(follows) or not (cache/(name+".olean")).exists()
 if dirty[name]:order.append(name)
 return dirty[name]
for root in ('OriginalSession','OriginalSkeletronPresentation'):visit(root)
for p in cache.rglob('*.olean'):
 relative=p.relative_to(cache)
 if str(relative.with_suffix('')) not in order:
  q=build/'Lean4Terria'/relative;q.parent.mkdir(parents=True,exist_ok=True);q.symlink_to(p)
(build/'modules.txt').write_text('\n'.join(order)+'\n')
PY
cd "$repo"
while IFS= read -r module; do
  printf 'Compiling %s\n' "$module" >&2
  mkdir -p "$(dirname -- "$build/Lean4Terria/$module.olean")"
  LEAN_PATH="$build:$repo/.lake/build/lib/lean" lean -o "$build/Lean4Terria/$module.olean" "Lean4Terria/$module.lean" >&2
done < "$build/modules.txt"
printf '%s\n' "$build"
