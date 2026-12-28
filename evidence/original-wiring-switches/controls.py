"""Negative controls: each mutant changes one branch of Lean4Terria/OriginalWiringSwitches.lean, is compiled in a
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

SRC = BASE / "Lean4Terria/OriginalWiringSwitches.lean"
INPUTS = [ROOT / "replay/replay-input.json"]
MUTANTS = [
    ("neighbour-order-up-first", "        | 0 => (x, y + 1) | 1 => (x, y - 1)", "        | 0 => (x, y - 1) | 1 => (x, y + 1)"),
    ("no-dedup-counts", "      match toProcess.get? (nx, ny) with\n      | some c =>", "      match (none : Option Nat) with\n      | some c =>"),
    ("start-cells-hit", "    if !skip.contains (x, y) then hitWireSingle rules x y", "    hitWireSingle rules x y"),
    ("colour-order-reversed", "  for color in [1:5] do", "  for color in [4, 3, 2, 1] do"),
    ("edge-bound-zero", "if !(nx ≥ 2 && nx < (rules.maxTilesX : Int) - 2", "if !(nx ≥ 0 && nx < (rules.maxTilesX : Int) - 2"),
    ("switch-toggles-frameX", "setTile x y { t with frame := some (frameX t, if frameY t == 0 then 18 else 0) }", "setTile x y { t with frame := some (if frameX t == 0 then 18 else 0, frameY t) }"),
    ("lever-delta-always-plus", "        delta := -36\n", ""),
    ("deactive-ignores-tile-above", "    if Tables.preventsActuationUnder a.toNat then return\n    if !OriginalHammerForeground.canKillTile (← get).st.terrain x y then return\n", "    pure ()\n"),
    ("lihzahrd-not-refused", "  if id == 226 && Float.ofInt y > rules.worldSurface && !rules.downedPlantBoss then return\n", ""),
    ("mech-no-pitch-draw", "  let (roll, random) := random.next (-10) 11", "  let (roll, random) := ((0 : Int), random)"),
    ("reactive-no-reframe", "  setTile x y { t with actuated := false }\n  squareTileFrame rules x y", "  setTile x y { t with actuated := false }"),
    ("start-count-3", "    toProcess := toProcess.insert p 4", "    toProcess := toProcess.insert p 3"),
    ("new-cell-count-2", "        toProcess := toProcess.insert (nx, ny) 3", "        toProcess := toProcess.insert (nx, ny) 2"),
    ("square-frame-row-major", "  for dx in [0:3] do\n    for dy in [0:3] do\n      tileFrame rules (x - 1 + dx) (y - 1 + dy)", "  for dy in [0:3] do\n    for dx in [0:3] do\n      tileFrame rules (x - 1 + dx) (y - 1 + dy)"),
    ("tileframe-bound-4", "  if !(x > 5 && y > 5 && x < (rules.maxTilesX : Int) - 5", "  if !(x > 4 && y > 4 && x < (rules.maxTilesX : Int) - 5"),
]


def main(names):
    outdir = ROOT / "controls-r4"; outdir.mkdir(exist_ok=True)  # fresh name; the repository folder is synced, so directories are never renamed
    resultsPath = outdir / "results.json"
    results = json.loads(resultsPath.read_text()) if resultsPath.exists() else {}
    original = SRC.read_text()
    for name, old, new in MUTANTS:
        if names and name not in names: continue
        assert original.count(old) == 1, f"{name}: anchor not unique/absent"
        mirror = outdir / name / "mirror/Lean4Terria"; mirror.mkdir(parents=True, exist_ok=True)
        mutated = mirror / "OriginalWiringSwitches.lean"
        mutated.write_text(original.replace(old, new))
        ok, what = build(outdir / name / "build", ROOT / "replay/WiringReplay.lean",
                         {"Lean4Terria.OriginalWiringSwitches": mutated}, share=ROOT / "build")
        rec = dict(mutantSha256=digest(mutated), old=old, new=new)
        if not ok:
            rec.update(outcome="BUILD-FAILED", stage=what)
        else:
            runs = []
            for k, inp in enumerate(INPUTS):
                try:
                    run = subprocess.run([what, str(inp)], cwd=BASE, capture_output=True, text=True, timeout=300)
                except subprocess.TimeoutExpired as e:  # the unmutated replay finishes in seconds
                    out = (e.stdout or b"").decode(errors="replace") if isinstance(e.stdout, bytes) else (e.stdout or "")
                    run = subprocess.CompletedProcess(e.cmd, 124, out + "\nTIMEOUT after 300 s (replay did not terminate)\n", "")
                (outdir / name / f"replay-{inp.stem}.log").write_text(run.stdout + run.stderr)
                fails = [l for l in run.stdout.splitlines() if l.startswith("FAIL")]
                runs.append(dict(input=inp.name, exit=run.returncode, total=next((l for l in run.stdout.splitlines() if l.startswith("total")), "TIMEOUT" if run.returncode == 124 else ""),
                                 firstFailures=fails[:3]))
            rec.update(outcome="DETECTED" if any(r["exit"] != 0 for r in runs) else "SURVIVED", runs=runs,
                       total=" | ".join(r["total"].split(";")[0] for r in runs))
        results[name] = rec
        print(name, rec["outcome"], rec.get("total", rec.get("stage", "")), flush=True)
        resultsPath.write_text(json.dumps(results, indent=1) + "\n")
    assert SRC.read_text() == original


if __name__ == "__main__":
    if sys.argv[1:2] == ["--rerun"]:  # rebuild + re-run recorded mutants without rewriting controls-r4/results.json
        import rerun_controls
        rerun_controls.main(sys.argv[2:])
    else:
        main(sys.argv[1:])
