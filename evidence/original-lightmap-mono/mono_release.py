"""Bind the Mono gate: formal source, released replay executable (reused unchanged), the double-water
control build, native Mono corpora and their capture metadata, and this directory's sources."""
from pathlib import Path
import hashlib, json, subprocess, sys, time
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from safeio import snapshot  # noqa: E402
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
REL = HERE.parent / "original-lightmap"
FORMAL = HERE.parents[1] / "Lean4Terria/OriginalLightMap.lean"
released = json.loads((REL / "RELEASE.json").read_text())
exe = REL / "build-release/ReplayLightMap"
dbl = HERE / "controls/double-water/build/ReplayLightMap"
assert sha(FORMAL) == released["formalSource"]["sha256"], "formal source changed since release"
assert sha(exe) == released["executable"]["sha256"], "released executable changed"
runs = []
for name in ("mono-arm64-5xp9ei7g", "mono-arm64-4wkvhs13", "mono-x86_64-e0_yskbg"):
    corpus = HERE / name / "corpus.bin"
    out = {}
    for label, binary in (("release", exe), ("doubleWaterControl", dbl)):
        p = subprocess.run([str(binary), str(corpus)], capture_output=True, text=True, timeout=1800)
        out[label] = {"exitCode": p.returncode, "total": [l for l in p.stdout.splitlines() if l.startswith("TOTAL")],
                      "firstMismatch": next((l for l in p.stderr.splitlines() if l.startswith("MISMATCH")), None)}
    runs.append({"capture": name, "corpusSha256": sha(corpus), "scalarsSha256": sha(str(corpus) + ".scalars.txt"),
                 "capture.json": json.loads((HERE / name / "capture.json").read_text()),
                 "inputIntegrity": json.loads((HERE / name / "input-integrity.json").read_text()), "replays": out})
files = ["MonoLightProbe.cs", "capture_mono.py", "gen_targets.py", "targets.txt", "targets.json", "safeio.py", "build.py",
         "ReplayLightMap.lean", "mono_release.py", "REPORT.md", "INTERFACE.md", "controls/double-water/OriginalLightMap.lean"]
src = {"Lean4Terria/OriginalLightMap.lean": sha(FORMAL), **{f".lake/original-lightmap-mono/{f}": sha(HERE / f) for f in files}}
(HERE / "source-sha256.json").write_text(json.dumps(src, indent=2) + "\n")
dr = json.loads((HERE / "controls/double-water/build/receipt.json").read_text())
ok = all(r["replays"]["release"]["exitCode"] == 0 and r["replays"]["doubleWaterControl"]["exitCode"] != 0 for r in runs)
release = {"gate": "shipped macOS Mono runtime for Lean4Terria.OriginalLightMap", "verdict": "MATCH" if ok else "FAILED",
           "time": time.strftime("%Y-%m-%dT%H:%M:%S"),
           "formalSource": {"path": "Lean4Terria/OriginalLightMap.lean", "sha256": sha(FORMAL), "unchanged": True},
           "releasedPackage": {"RELEASE.json": sha(REL / "RELEASE.json"), "replayExecutable": sha(exe),
                               "responseFile": released["responseFile"]["sha256"], "olean": released["formalSource"]["olean"],
                               "object": released["formalSource"]["object"]},
           "doubleWaterControl": {"source": sha(HERE / "controls/double-water/OriginalLightMap.lean"),
                                  "executable": dr["executable"]["sha256"], "responseFile": dr["responseFile"]["sha256"],
                                  "units": dr["units"], "receipt": sha(HERE / "controls/double-water/build/receipt.json")},
           "runs": runs, "integrityAtRelease": snapshot(), "sourceSha256File": sha(HERE / "source-sha256.json")}
(HERE / "RELEASE.json").write_text(json.dumps(release, indent=2) + "\n")
for r in runs:
    print(r["capture"], r["replays"]["release"]["total"], r["replays"]["doubleWaterControl"]["total"])
print(release["verdict"])
