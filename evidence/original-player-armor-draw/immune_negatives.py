"""Root review follow-up: compiled, linked single-edit mutants of the public immuneAlpha / immuneAlphaPure, replayed
with ReplayImmune on the ImmuneProbe corpora. Appends to immune-negatives.ndjson; deletes nothing.
    python3 -I immune_negatives.py RUN_NAME CORPUS [CORPUS ...]"""
import hashlib, json, subprocess, sys, time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from build import build, REPO
M = "Lean4Terria.OriginalPlayerArmorDraw"
BLOCK_A = "  if shadow > 0 then a := a * (1 - shadow)\n  if p.shimmerTransparency > 0 then\n    if p.shimmerTransparency.toFloat >= 0.8"
BLOCK_P = "  if shadow > 0 then a := a * (1 - shadow)\n  if p.shimmerTransparency > 0 then a := a * (1 - p.shimmerTransparency)"
MUTANTS = [
 ("immune-alpha-shadow", BLOCK_A, BLOCK_A.replace("a * (1 - shadow)", "a * (1 - shadow * 0.5)", 1)),  # = run2 survivor
 ("immune-alpha-shadow-dropped", BLOCK_A, BLOCK_A.replace("if shadow > 0 then", "if false then", 1)),
 ("immune-alpha-shadow-ge", BLOCK_A, BLOCK_A.replace("if shadow > 0 then", "if shadow >= 0 then", 1)),
 ("immune-pure-shadow", BLOCK_P, BLOCK_P.replace("a * (1 - shadow)", "a * (1 - shadow * 0.5)", 1)),
 ("immune-pure-shadow-dropped", BLOCK_P, BLOCK_P.replace("if shadow > 0 then", "if false then", 1)),
 ("immune-pure-shadow-squared", BLOCK_P, BLOCK_P.replace("a * (1 - shadow)", "a * (1 - shadow) * (1 - shadow)", 1)),
]
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
run_name, corpora = sys.argv[1], [Path(c).resolve() for c in sys.argv[2:]]
root = HERE / run_name; root.mkdir(exist_ok=False)
log = (HERE / "immune-negatives.ndjson").open("a")
formal = REPO / "Lean4Terria/OriginalPlayerArmorDraw.lean"
text = formal.read_text()
for name, old, new in MUTANTS:
    if text.count(old) != 1:
        rec = {"name": name, "status": "mutation-not-applicable", "occurrences": text.count(old)}
        log.write(json.dumps(rec) + "\n"); log.flush(); print(rec); continue
    mdir = root / name; mdir.mkdir()
    mutated = mdir / formal.name; mutated.write_text(text.replace(old, new, 1))
    rec = {"name": name, "formalSha256": sha(formal), "mutantSourceSha256": sha(mutated), "old": old, "new": new, "time": time.time()}
    try:
        exe = build(mdir / "build", "ReplayImmune.lean", {M: str(mutated)}); rec["executableSha256"] = sha(exe)
    except Exception as e:
        rec["status"] = "build-failed"; rec["error"] = str(e); log.write(json.dumps(rec) + "\n"); log.flush(); print(name, "build-failed"); continue
    runs = []
    for c in corpora:
        out = mdir / ("replay-" + c.parent.name + ".txt")
        p = subprocess.run([str(exe), str(c), "2"], capture_output=True, text=True, timeout=1800)
        out.write_text(p.stdout + p.stderr)
        tot = [l for l in p.stdout.splitlines() if l.startswith("TOTAL")]
        runs.append({"corpus": str(c), "exit": p.returncode, "total": tot[0] if tot else None, "outputSha256": sha(out)})
    rec["runs"] = runs; rec["status"] = "detected" if any(r["exit"] != 0 for r in runs) else "survived"
    log.write(json.dumps(rec) + "\n"); log.flush(); print(name, rec["status"], [r["total"] for r in runs])
