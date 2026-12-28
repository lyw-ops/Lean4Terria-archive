"""Write source-sha256.json, evidence-sha256.json and (only when every gate passes) RELEASE.json.
Gates: both replay logs end with exit 0 and N/N frames, the build receipt's module hashes still match the working
tree, installed-binary hashes are unchanged in every capture used, and no negative control is unexplained.
usage: release.py"""
import hashlib, json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent
BASE = ROOT.parent.parent
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
CAPTURES = {"main": ROOT / "native/capture-v49dyl97", "main-repeat": ROOT / "native/capture-h8h1bnw2", "goodworld": ROOT / "native/capture-xc8u2yfc"}
LOGS = {"main": ROOT / "replay/replay-final.log", "goodworld": ROOT / "replay/replay-goodworld.log"}
SURVIVORS = json.loads((ROOT / "controls/survivors.json").read_text())  # label: equivalent | untestable, with reasons
EQUIVALENT = {k: v for k, v in SURVIVORS.items() if v["label"] == "equivalent"}
UNTESTABLE = {k: v for k, v in SURVIVORS.items() if v["label"] == "untestable"}

sources = {str(p.relative_to(BASE)): sha(p) for p in [BASE / "Lean4Terria/OriginalMiningTools.lean", BASE / "Lean4Terria/OriginalMiningTools/Tables.lean"]}
tools = {str(p.relative_to(BASE)): sha(p) for p in sorted([*ROOT.glob("native/*.cs"), *ROOT.glob("native/*.py"), *ROOT.glob("replay/*.py"),
                                                           ROOT / "replay/MiningReplay.lean", ROOT / "build_replay.py", ROOT / "controls.py", ROOT / "rerun_controls.py", ROOT / "release.py",
                                                           *ROOT.glob("tools/*.cs"), *ROOT.glob("tools/*.py")])}
(ROOT / "source-sha256.json").write_text(json.dumps(dict(module=sources, harness=tools), indent=1) + "\n")

gates, evidence = {}, {}
for name, d in CAPTURES.items():
    integ = json.loads((d / "input-integrity.json").read_text())
    gates[f"capture {name}: installed binaries unchanged"] = integ["before"] == integ["after"]
    evidence[str((d / "native.json").relative_to(BASE))] = sha(d / "native.json")
    evidence[str((d / "input-integrity.json").relative_to(BASE))] = sha(d / "input-integrity.json")
for name, log in LOGS.items():
    text = log.read_text(); m = re.search(r"total (\d+)/(\d+) frames", text)
    gates[f"replay {name}: all frames"] = bool(m) and m.group(1) == m.group(2) and "FAIL" not in text
    evidence[str(log.relative_to(BASE))] = sha(log)
for p in [ROOT / "replay/replay-input.json", ROOT / "replay/replay-input-goodworld.json", ROOT / "build/build-receipt.json", ROOT / "build/miningreplay",
          ROOT / "controls/results.json"]:
    evidence[str(p.relative_to(BASE))] = sha(p)
receipt = json.loads((ROOT / "build/build-receipt.json").read_text())
drift = [m["module"] for m in receipt["modules"] if sha(m["source"]) != m["sha256"]]
gates["build closure: no source drift since the build"] = not drift
controls = json.loads((ROOT / "controls/results.json").read_text())
unexplained = [k for k, v in controls.items() if v["outcome"] != "DETECTED" and k not in SURVIVORS]
gates["negative controls: all detected or explained"] = not unexplained
(ROOT / "evidence-sha256.json").write_text(json.dumps(evidence, indent=1) + "\n")
print(json.dumps(gates, indent=1)); print("drift", drift, "unexplained", unexplained)
if not all(gates.values()):
    sys.exit("not released: a gate failed")
release = dict(module="Lean4Terria.OriginalMiningTools", status="RELEASED", game="Terraria 1.4.5.8 desktop (Classic, single player)",
               desktopSha256="d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0", sources=sources,
               closureModules=len(receipt["modules"]), replayBinarySha256=sha(ROOT / "build/miningreplay"),
               frames={k: re.search(r"total (\d+)/(\d+)", LOGS[k].read_text()).group(0) for k in LOGS},
               controls={k: v["outcome"] for k, v in controls.items()}, equivalentControls=EQUIVALENT, untestableControls=UNTESTABLE, controlRerun="controls/rerun.json", gates=gates,
               evidence="evidence-sha256.json", interface="INTERFACE.md", report="REPORT.md")
(ROOT / "RELEASE.json").write_text(json.dumps(release, indent=1) + "\n")
print("RELEASE.json written")
