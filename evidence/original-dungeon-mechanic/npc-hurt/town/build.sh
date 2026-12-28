#!/usr/bin/env bash
# Privately compile the changed modules and every module that depends on them and is needed by
# the given target modules (default: the replays' imports), in import order. Prints the root.
set -euo pipefail
here="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
repo="$(cd -- "$here/../../../.." && pwd -P)"
cd "$repo"
build="$(mktemp -d "$here/lean-build.XXXXXXXX")"
mkdir "$build/Lean4Terria"
order="$(python3 -B -I - "$repo" "$@" <<'PY'
import re, sys
from pathlib import Path
repo = Path(sys.argv[1])
targets = sys.argv[2:] or ["OriginalDungeonMechanic", "OriginalForestGuide", "OriginalSession", "OriginalCombat"]
changed = {"OriginalTownCombat", "OriginalDungeonMechanic", "OriginalForestGuide"}
def imports(mod):
    path = repo / "Lean4Terria" / (mod.replace(".", "/") + ".lean")
    out = []
    for line in path.read_text().splitlines():
        m = re.match(r"import Lean4Terria\.(\S+)", line)
        if m: out.append(m.group(1))
    return out
seen, order, dirty = set(), [], {}
def visit(mod):
    if mod in seen: return dirty[mod]
    seen.add(mod)
    d = mod in changed
    for dep in imports(mod):
        d = visit(dep) or d
    dirty[mod] = d
    if d: order.append(mod)
    return d
for t in targets: visit(t)
print("\n".join(order))
PY
)"
python3 -B -I - "$repo/.lake/build/lib/lean/Lean4Terria" "$build/Lean4Terria" $order <<'PY'
from pathlib import Path
import sys
source, target = map(Path, sys.argv[1:3])
skip = {Path(name.replace(".", "/") + ".olean") for name in sys.argv[3:]}
for artifact in source.rglob("*.olean"):
    relative = artifact.relative_to(source)
    if relative not in skip:
        out = target / relative
        out.parent.mkdir(exist_ok=True, parents=True)
        out.symlink_to(artifact)
PY
for module in $order; do
  mkdir -p "$(dirname "$build/Lean4Terria/${module//.//}.olean")"
  LEAN_PATH="$build:$repo/.lake/build/lib/lean" lean -o "$build/Lean4Terria/${module//.//}.olean" \
    "Lean4Terria/${module//.//}.lean" >&2
done
echo "$build"
