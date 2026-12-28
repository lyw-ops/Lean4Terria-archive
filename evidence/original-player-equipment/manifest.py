"""Write source-sha256.json: the formal sources, the import closure of each accepted private build,
and the evidence files. Asserts that the formal sources are the ones the accepted builds compiled."""
from pathlib import Path
import hashlib, json
ROOT = Path(__file__).resolve().parent
BASE = ROOT.parent.parent
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
FORMAL = ["Lean4Terria/OriginalPlayerEquipment.lean", "Lean4Terria/OriginalPlayerEquipment/Model.lean",
          "Lean4Terria/OriginalPlayerEquipment/Tables.lean", "Lean4Terria/OriginalPlayerFile.lean"]
formal = {p: sha(BASE / p) for p in FORMAL}
closures = {}
for build in ("codec", "effects", "compat"):
    receipt = json.loads((ROOT / "build" / build / "build-receipt.json").read_text())
    closures[build] = {m["module"]: m["sha256"] for m in receipt["modules"]}
    for p, h in formal.items():
        module = p[:-5].replace("/", ".")
        if module in closures[build]:
            assert closures[build][module] == h, (build, module, "the accepted build compiled another source")
names = ["INTERFACE.md", "REPORT.md", "EquipProbe.cs", "capture.py", "safeio.py", "build_replay.py", "stubs.c", "ilscan.py",
         "gen_tables.py", "tables.json", "scenarios.py", "scenarios.json", "CodecReplay.lean", "EffectsReplay.lean",
         "CompatCheck.lean", "controls.py", "controls.log", "controls/results.json", "manifest.py",
         "OriginalPlayerFile.before.lean", "lean-written.json", "codec-decode.log", "codec-verify.log", "effects-replay.log",
         "effects-replay-first.log", "codec-verify-first.log",
         "codec-c8rhacdx/native.json", "codec-c8rhacdx/input-integrity.json", "readback-070j11cx/native.json",
         "readback-070j11cx/input-integrity.json", "effects-cmix2z2a/native.json", "effects-cmix2z2a/input-integrity.json",
         "survey-xesocg2_/native.json", "survey-xesocg2_/input-integrity.json",
         "build/codec/codecreplay", "build/effects/effectsreplay", "build/compat/compatcheck"]
evidence = {n: sha(ROOT / n) for n in names if (ROOT / n).exists()}
missing = [n for n in names if not (ROOT / n).exists()]
(ROOT / "source-sha256.json").write_text(json.dumps(dict(formal=formal, importClosureAtBuild=closures, evidence=evidence, missing=missing), indent=1) + "\n")
print(json.dumps(formal, indent=1)); print("evidence", len(evidence), "missing", missing)
