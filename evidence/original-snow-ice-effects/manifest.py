"""Write source-sha256.json: the two formal modules, the drivers, probes, accepted native captures,
logs, build receipts and control results. usage: manifest.py"""
from pathlib import Path
import hashlib, json
ROOT = Path(__file__).resolve().parent
BASE = ROOT.parent.parent
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
formal = {str(p.relative_to(BASE)): sha(p) for p in (BASE / "Lean4Terria/OriginalSnowIceEffects.lean", BASE / "Lean4Terria/OriginalSnowIceDust.lean")}
names = ["PrefixReplay.lean", "DustReplay.lean", "build_replay.py", "controls.py", "manifest.py", "safeio.py",
         "prefix_capture.py", "dust_capture.py", "SnowIcePrefixProbe.cs", "SnowIcePrefixPatch.cs", "SnowIceDustProbe.cs",
         "SnowIceDustPatch.cs", "prefix-wl5psa3y/native.json", "prefix-wl5psa3y/input-integrity.json",
         "dust-bnvv9i44/native.json", "dust-bnvv9i44/input-integrity.json", "prefix-replay.log", "dust-replay.log",
         "prefix-replay-first.log", "prefix-replay-audited-ground.log", "build/prefix/build-receipt.json", "build/dust/build-receipt.json",
         "build/prefix/prefixreplay", "build/dust/dustreplay", "controls/results.json", "controls.log",
         "INTERFACE.md", "REPORT.md"]
evidence = {n: sha(ROOT / n) for n in names if (ROOT / n).exists()}
missing = [n for n in names if not (ROOT / n).exists()]
closure = {m["module"]: m["sha256"] for m in json.loads((ROOT / "build/dust/build-receipt.json").read_text())["modules"]}
(ROOT / "source-sha256.json").write_text(json.dumps(dict(formal=formal, importClosureAtBuild=closure, evidence=evidence, missing=missing), indent=1) + "\n")
print(json.dumps(formal, indent=1)); print("evidence", len(evidence), "missing", missing)
