"""Freeze (cp -c -p) the Lean4Terria import closure of the module and the replay drivers into frozen-src/.
usage: python3 -I freeze.py DRIVER.lean ...   (re-running refuses to overwrite an existing frozen-src)"""
import hashlib, re, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
IMPORT = re.compile(r"^import\s+(Lean4Terria\.[\w.]+)", re.M)
OWN = "Lean4Terria.OriginalEyeOfCthulhu"
roots = [OWN] + [m for d in sys.argv[1:] for m in IMPORT.findall((HERE / d).read_text())]
seen, order = set(), []
def visit(m):
    if m in seen: return
    seen.add(m)
    for d in IMPORT.findall((REPO / (m.replace('.', '/') + '.lean')).read_text()): visit(d)
    order.append(m)
for r in roots: visit(r)
out = HERE / "frozen-src"
out.mkdir(exist_ok=False)
lines = []
for m in order:
    if m == OWN: continue
    rel = m.replace('.', '/') + '.lean'
    (out / rel).parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["cp", "-c", "-p", str(REPO / rel), str(out / rel)], check=True)
    lines.append(hashlib.sha256((out / rel).read_bytes()).hexdigest() + "  " + rel)
(HERE / "frozen-src-sha256.txt").write_text("\n".join(lines) + "\n")
print(len(lines), "modules frozen")
