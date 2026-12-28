"""Write source-sha256.json for the voice supplement; asserts that every accepted private build here
compiled the released OriginalPlayerFile.lean and that the frozen equipment sources are unchanged."""
from pathlib import Path
import hashlib, json
ROOT = Path(__file__).resolve().parent
BASE = ROOT.parent.parent
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
formal = {"Lean4Terria/OriginalPlayerFile.lean": sha(BASE / "Lean4Terria/OriginalPlayerFile.lean")}
closures = {}
for build in ("voice", "oldcodec", "oldcompat", "voicecompat"):
    receipt = json.loads((ROOT / "build" / build / "build-receipt.json").read_text())
    closures[build] = {m["module"]: m["sha256"] for m in receipt["modules"]}
    assert closures[build]["Lean4Terria.OriginalPlayerFile"] == formal["Lean4Terria/OriginalPlayerFile.lean"], build
old = json.loads((ROOT.parent / "original-player-equipment/source-sha256.json").read_text())
frozen = {p: sha(BASE / p) for p in old["formal"] if "OriginalPlayerEquipment" in p}
assert all(old["formal"][p] == h for p, h in frozen.items()), "a frozen equipment source changed"
names = ["INTERFACE.md", "REPORT.md", "EquipProbe.cs", "capture.py", "safeio.py", "build_replay.py", "stubs.c", "VoiceReplay.lean",
         "VoiceCompat.lean", "controls.py", "controls.log", "controls/results.json", "manifest.py", "OriginalPlayerFile.released-equipment.lean",
         "lean-written-voice.json", "voice-decode.log", "voice-verify.log", "old-codec-decode.log", "old-codec-verify.log",
         "old-fixtures-lean-written.json", "voice-6detrz2l/native.json", "voice-6detrz2l/input-integrity.json",
         "readback-hly8ceh8/native.json", "readback-hly8ceh8/input-integrity.json", "il/Player.Serialize.il", "il/Player.Deserialize.il",
         "il/Player.LoadPlayer_LastMinuteFixes.il", "build/voice/voicereplay", "build/oldcodec/codecreplay", "build/oldcompat/compatcheck",
         "build/voicecompat/voicecompat"]
evidence = {n: sha(ROOT / n) for n in names if (ROOT / n).exists()}
missing = [n for n in names if not (ROOT / n).exists()]
(ROOT / "source-sha256.json").write_text(json.dumps(dict(formal=formal, frozenEquipmentSources=frozen, importClosureAtBuild=closures, evidence=evidence, missing=missing), indent=1) + "\n")
print(formal, "evidence", len(evidence), "missing", missing)
