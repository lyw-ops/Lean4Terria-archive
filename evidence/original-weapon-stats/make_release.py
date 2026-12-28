"""Recompute source-sha256.json and RELEASE.json from the files on disk and controls/results.json."""
import hashlib, json, glob
from pathlib import Path
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
B = "../../"
DIRS = ["survey-dghqak8n", "sweep-i8vajfvu", "prefix-impcqq22", "stats-wvidlooi"]
src = {p: sha(B + p) for p in ["Lean4Terria/OriginalWeaponStats.lean", "Lean4Terria/OriginalWeaponStats/Model.lean", "Lean4Terria/OriginalWeaponStats/Tables.lean"]}
cap = {}
for d in DIRS:
    for f in Path(d).glob("*"):
        if f.is_file() and f.name in ("native.json", "input-integrity.json", "prefix-scenarios.json", "sweep-scenarios.json", "stats-scenarios.json", "WeaponProbe.cs", "WeaponProbe.dll"):
            cap[f"{d}/{f.name}"] = sha(f)
tools = {f: sha(f) for f in ["WeaponProbe.cs", "WeaponReplay.lean", "gen_tables.py", "scenarios.py", "controls.py", "capture.py", "build_replay.py", "run_replay.py", "make_release.py"]}
tools.update({f: sha(f) for f in glob.glob("il-*.txt")})
json.dump(dict(sources=src, captures=cap, tools=tools, replayBinary={"build-replay/weaponreplay": sha("build-replay/weaponreplay")},
               desktopTerrariaExeSha256="d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0"), open("source-sha256.json", "w"), indent=1)
res = json.load(open("controls/results.json"))
rel = json.load(open("RELEASE.json"))
rel.update(sourceHashes=src, replay="replay-4.log",
  comparisons=dict(survey=31591, sweep=209899, prefix=765302, stats=54314),
  negativeControls=dict(total=len(res), detected=sum(x["detected"] for x in res), untestable=[x["name"] for x in res if x.get("untestable")], buildFailures=0,
    note="table-pool-sword-drops-81: first attempt had a wrong pattern (never built, not counted); rerun detected. effects-minion-crit survived against the first replay (coverage hole found by Root review); closed with Wizard/Necro set ticks (replay-4.log) and two sibling mutants. The 33 other controls ran against the earlier, weaker replay (stats-w102rw_3); the new replay only adds checks."),
  limits=rel["limits"] + ["Wizard/Necro pieces have untranslated own effects in OriginalPlayerEquipment (reported unsupported); their crit is verified as native(whole) == 4 + sum(native single pieces over 4) + this module's set-bonus delta, not as a full-equipment equality"])
json.dump(rel, open("RELEASE.json", "w"), indent=1)
