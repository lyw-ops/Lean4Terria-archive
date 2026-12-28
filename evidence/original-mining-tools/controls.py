"""Negative controls: each mutant changes one branch of Lean4Terria/OriginalMiningTools.lean, is compiled in a
mirror tree (build_replay.py override, other modules shared from build/), linked with the unchanged replay and run
against the same native capture. A control is DETECTED when the replay exits non-zero.
usage: controls.py [name ...]   -> controls/<name>/ + controls/results.json"""
import json, subprocess, sys
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent
BASE = ROOT.parent.parent
sys.path.insert(0, str(ROOT))
from build_replay import build, digest

SRC = BASE / "Lean4Terria/OriginalMiningTools.lean"
INPUTS = [ROOT / "replay/replay-input.json", ROOT / "replay/replay-input-goodworld.json"]
MUTANTS = [
    ("no-adddamage-draw", "    let (_, random) := random.nextInt\n    let h := sortSlots h slot", "    let h := sortSlots h slot"),
    ("no-centre-reroll", "  if reset && x > 0 && y > 0", "  if false && reset && x > 0 && y > 0"),
    ("no-transform-guard", "&& transformsOnKill (typeOf t) then damage := 0", "&& false then damage := 0"),
    ("hellstone-power-55", "else if t == 58 && p < 65 then d := 0", "else if t == 58 && p < 55 then d := 0"),
    ("demonite-surface-gate", "else if (t == 22 || t == 204) && yF > rules.worldSurface && p < 55", "else if (t == 22 || t == 204) && yF < rules.worldSurface && p < 55"),
    ("dirt-single-power", "if t == 147 || t == 0 || t == 40", "if t == 147 || t == 40"),
    ("reach-no-minus-one", "(s.position.x + single s.width) / 16).toFloat.ceil.toInt64.toInt - 1 + rx", "(s.position.x + single s.width) / 16).toFloat.ceil.toInt64.toInt + rx"),
    ("prune-only-on-break", "  if damage != 0 then\n    modify", "  if damage >= 100 then\n    modify"),
    ("no-clear-mining-cache", "    clearMiningCacheAt x y\n    if rules.netMode", "    if rules.netMode"),
    ("item-time-from-animation", "      itemTime := some ((single pick.useTime * swing.pickSpeed)", "      itemTime := some ((single pick.useAnimation * swing.pickSpeed)"),
    ("pound-release-kept", "      -- TryPoundingTile: hammer = 0 only clears an armed poundRelease\n      poundRelease := false", "      -- TryPoundingTile: hammer = 0 only clears an armed poundRelease\n      poundRelease := poundRelease"),
    ("single-hitobject", "      let (_, s') := (do let _ ← hitObject tx ty; pickTile", "      let (_, s') := (do pickTile"),
    ("sort-no-buffer-clear", "    if slot != b then h := { h with data := h.data.set! b {} }\n", ""),
    ("no-lava-on-hellstone", "{ cleared with liquid := some ⟨.lava, 128⟩ }", "cleared"),
    ("no-cursor-icon", "  let cursorItemIconEnabled := !rules.gamepadDisableCursorItemIcon", "  let cursorItemIconEnabled := false"),
]


def main(names):
    outdir = ROOT / "controls"; outdir.mkdir(exist_ok=True)
    resultsPath = outdir / "results.json"
    results = json.loads(resultsPath.read_text()) if resultsPath.exists() else {}
    original = SRC.read_text()
    for name, old, new in MUTANTS:
        if names and name not in names: continue
        assert original.count(old) == 1, f"{name}: anchor not unique/absent"
        mirror = outdir / name / "mirror/Lean4Terria"; mirror.mkdir(parents=True, exist_ok=True)
        mutated = mirror / "OriginalMiningTools.lean"
        mutated.write_text(original.replace(old, new))
        ok, what = build(outdir / name / "build", ROOT / "replay/MiningReplay.lean",
                         {"Lean4Terria.OriginalMiningTools": mutated}, share=ROOT / "build")
        rec = dict(mutantSha256=digest(mutated), old=old, new=new)
        if not ok:
            rec.update(outcome="BUILD-FAILED", stage=what)
        else:
            runs = []
            for k, inp in enumerate(INPUTS):
                run = subprocess.run([what, str(inp)], cwd=BASE, capture_output=True, text=True, timeout=3600)
                (outdir / name / f"replay-{inp.stem}.log").write_text(run.stdout + run.stderr)
                fails = [l for l in run.stdout.splitlines() if l.startswith("FAIL")]
                runs.append(dict(input=inp.name, exit=run.returncode, total=next((l for l in run.stdout.splitlines() if l.startswith("total")), ""),
                                 firstFailures=fails[:3]))
            rec.update(outcome="DETECTED" if any(r["exit"] != 0 for r in runs) else "SURVIVED", runs=runs,
                       total=" | ".join(r["total"].split(";")[0] for r in runs))
        results[name] = rec
        print(name, rec["outcome"], rec.get("total", rec.get("stage", "")), flush=True)
        resultsPath.write_text(json.dumps(results, indent=1) + "\n")
    assert SRC.read_text() == original


if __name__ == "__main__":
    if sys.argv[1:2] == ["--rerun"]:  # rebuild + re-run recorded mutants without rewriting results.json
        import rerun_controls
        rerun_controls.main(sys.argv[2:])
    else:
        main(sys.argv[1:])
