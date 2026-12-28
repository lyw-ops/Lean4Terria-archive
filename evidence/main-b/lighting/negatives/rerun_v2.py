"""Run the round-1 mutant executables (unchanged binaries) on scenario-v2 against its native capture.
    python3 -I rerun_v2.py NATIVE_V2"""
import hashlib, json, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; LIGHT = HERE.parent
native = Path(sys.argv[1]).resolve()
r1 = json.loads((HERE / "results.json").read_text())
out = []
for r in r1["results"]:
    d = HERE / r["name"]; exe = d / "build/JointLighting"
    assert hashlib.sha256(exe.read_bytes()).hexdigest() == r["exeSha256"], r["name"]
    lean = d / "lean-v2.txt"
    subprocess.run([str(exe), "run", str(LIGHT / "world/seed42-small.wld"), str(LIGHT / "scenario-v2.txt"), str(lean)], check=True)
    c = subprocess.run([sys.executable, "-I", str(LIGHT / "compare.py"), str(lean), str(native)], capture_output=True, text=True)
    s = "detected" if c.returncode else "SURVIVED"
    out.append({"name": r["name"], "v1": r["status"], "v2": s, "v2compare": c.stdout.strip().splitlines()[-1]})
    print(r["name"], r["status"], s, out[-1]["v2compare"])
(HERE / "results-v2.json").write_text(json.dumps({"native": str(native), "results": out}, indent=2) + "\n")
