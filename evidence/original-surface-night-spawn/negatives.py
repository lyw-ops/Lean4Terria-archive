"""Compiled negative controls for OriginalSurfaceNightSpawn.lean.

Each mutant replaces exactly one occurrence of `old` by `new` in the REAL formal source, in its own
mirror tree `controls/<run>/<name>/Lean4Terria/<Module>.lean`, is built through the whole private
Lean -> C -> object -> response file -> link pipeline (build.py, own LEAN_PATH, closure
recompiled) and then run. Every mutant runs ReplayNight on the native corpus. A build failure
is recorded and never counted. Every attempt is appended to negative-attempts.ndjson.

    python3 -I negatives.py RUN CORPUS [JOBS] [NAME_FILTER]
"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import hashlib, json, subprocess, sys, time

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build as builder  # noqa: E402

SPAWN, LUCK = "Lean4Terria.OriginalForestSpawn", "Lean4Terria.OriginalLuck"

MUTANTS = [
    ('family-table-shift', 'Lean4Terria.OriginalSurfaceNightSpawn', "family 1 uses 186's zombies", '| 1 => (132, -28, -29) | 2 => (186, -30, -31)', '| 1 => (186, -30, -31) | 2 => (132, -28, -29)'),
    ('small-big-swapped', 'Lean4Terria.OriginalSurfaceNightSpawn', 'small/big zombie swapped', 't := if (← ops.next (site "IL_b861") 2) == 0 then small else big', 't := if (← ops.next (site "IL_b861") 2) == 0 then big else small'),
    ('variant-roll-4', 'Lean4Terria.OriginalSurfaceNightSpawn', 'zombie variant Next(4)', 'if (← ops.next (site "IL_b854") 3) == 0 then', 'if (← ops.next (site "IL_b854") 4) == 0 then'),
    ('torch-armed-no-expert', 'Lean4Terria.OriginalSurfaceNightSpawn', 'armed torch zombie outside expert', '  if (← ops.next (site "IL_b5d2") s.torchZombieChance) == 0 then\n    if s.canSpawnArmed && c.expertMode then', '  if (← ops.next (site "IL_b5d2") s.torchZombieChance) == 0 then\n    if s.canSpawnArmed then'),
    ('torch-ignores-health', 'Lean4Terria.OriginalSurfaceNightSpawn', 'torch chance always 12', '  let torch := if playerHasStartingHealth then', '  let torch := if false then'),
    ('torch-min-3', 'Lean4Terria.OriginalSurfaceNightSpawn', 'torch chance floor 3', '      if t < 2 then 2 else t', '      if t < 3 then 3 else t'),
    ('torch-players-div3', 'Lean4Terria.OriginalSurfaceNightSpawn', 'torch uses players/3', '      let t := 5 - numberOfActivePlayers.tdiv 2', '      let t := 5 - numberOfActivePlayers.tdiv 3'),
    ('eye-next5', 'Lean4Terria.OriginalSurfaceNightSpawn', 'Demon Eye on Next(5)', 'let mut eye := (← ops.next (site "IL_acda") 6) == 0', 'let mut eye := (← ops.next (site "IL_acda") 5) == 0'),
    ('newmoon-phase0', 'Lean4Terria.OriginalSurfaceNightSpawn', 'second eye roll at phase 0', 'if !eye && c.moonPhase == 4 then', 'if !eye && c.moonPhase == 0 then'),
    ('eye-pair-order', 'Lean4Terria.OriginalSurfaceNightSpawn', 'base eye before small eye', "      let a ← born smallIl { typeId := small, x := bx, y := by' }\n      let b ← born baseIl { typeId := base, x := bx, y := by' }", "      let b ← born baseIl { typeId := base, x := bx, y := by' }\n      let a ← born smallIl { typeId := small, x := bx, y := by' }"),
    ('eye-small-next2', 'Lean4Terria.OriginalSurfaceNightSpawn', 'small eye on Next(2)', '    if (← ops.next (site rollIl) 3) == 0 then', '    if (← ops.next (site rollIl) 2) == 0 then'),
    ('eye43-next3', 'Lean4Terria.OriginalSurfaceNightSpawn', '-43 on Next(3)', 'if (← ops.next (site "IL_ada8") 4) == 0 then -43 else 2', 'if (← ops.next (site "IL_ada8") 3) == 0 then -43 else 2'),
    ('eye-variant-shift', 'Lean4Terria.OriginalSurfaceNightSpawn', 'variant 0 spawns 191', '[(0, "IL_ae21", -38, "IL_ae28", 190, "IL_ae55"), (1, "IL_ae91", -39, "IL_ae98", 191, "IL_aec5"),', '[(0, "IL_ae21", -39, "IL_ae28", 191, "IL_ae55"), (1, "IL_ae91", -38, "IL_ae98", 190, "IL_aec5"),'),
    ('firefly-offsets-swapped', 'Lean4Terria.OriginalSurfaceNightSpawn', 'left/right firefly offsets swapped', '[("IL_aaec", "IL_aaf3", -16, 0), ("IL_ab2d", "IL_ab34", 16, 0),', '[("IL_aaec", "IL_aaf3", 16, 0), ("IL_ab2d", "IL_ab34", -16, 0),'),
    ('firefly-surface-before-draw', 'Lean4Terria.OriginalSurfaceNightSpawn', 'surface test before the firefly draw', '    if (← ops.next (site "IL_aa8c") c.fireFlyChance) == 0 && !(Float.ofInt c.y > c.worldSurface) then', '    if !(Float.ofInt c.y > c.worldSurface) && (← ops.next (site "IL_aa8c") c.fireFlyChance) == 0 then'),
    ('firefly-no-492', 'Lean4Terria.OriginalSurfaceNightSpawn', 'fireflies not on 492', 'let grass := [2, 477, 109, 492].contains c.tileType', 'let grass := [2, 477, 109].contains c.tileType'),
    ('firefly-in-rain', 'Lean4Terria.OriginalSurfaceNightSpawn', 'fireflies in rain', 'if !c.tooWindyForButterflies && grass && !c.raining then', 'if !c.tooWindyForButterflies && grass then'),
    ('firefly-wind-ignored', 'Lean4Terria.OriginalSurfaceNightSpawn', 'fireflies in wind', 'if !c.tooWindyForButterflies && grass && !c.raining then', 'if grass && !c.raining then'),
    ('firefly-multiple-uses-chance', 'Lean4Terria.OriginalSurfaceNightSpawn', 'firefly multiples use fireFlyChance', '        if (← ops.next (site il) c.fireFlyMultiple) == 0 then', '        if (← ops.next (site il) c.fireFlyChance) == 0 then'),
    ('badluck-plain-next', 'Lean4Terria.OriginalSurfaceNightSpawn', 'RollOnlyBadLuck(300) as plain Next(300)', '  let _ ← ops.rollOnlyBadLuck (site "IL_b0a2") 300\n', '  let _ ← ops.next (site "IL_b0a2") 300\n'),
    ('badluck-one-draw', 'Lean4Terria.OriginalSurfaceNightSpawn', 'second RollOnlyBadLuck(300) missing', '  let _ ← ops.rollOnlyBadLuck (site "IL_b0ec") 300\n', ''),
    ('ice-no-162', 'Lean4Terria.OriginalSurfaceNightSpawn', 'tile 162 not icy', 'if c.icesSnow || c.tileType == 162 then', 'if c.icesSnow then'),
    ('ice-armed-roll-skipped', 'Lean4Terria.OriginalSurfaceNightSpawn', 'armed ice zombie without its roll', '      if (← ops.next (site "IL_b311") 2) == 0 then\n        return .spawned [← born "IL_b318"', '      if true then\n        return .spawned [← born "IL_b318"'),
    ('rain-223-inverted', 'Lean4Terria.OriginalSurfaceNightSpawn', 'raincoat zombie on Next(3) == 0', '      if (← ops.next (site "IL_b39b") 3) != 0 then', '      if (← ops.next (site "IL_b39b") 3) == 0 then'),
    ('rain-54-55-swapped', 'Lean4Terria.OriginalSurfaceNightSpawn', '-54/-55 swapped', 'let t : Int := if (← ops.next (site "IL_b3d9") 2) == 0 then -54 else -55', 'let t : Int := if (← ops.next (site "IL_b3d9") 2) == 0 then -55 else -54'),
    ('halloween-301-next10', 'Lean4Terria.OriginalSurfaceNightSpawn', 'Halloween 301 on Next(10)', 'if (← ops.next (site "IL_ac00") 12) == 0 then', 'if (← ops.next (site "IL_ac00") 10) == 0 then'),
    ('pumpkin-eye-range', 'Lean4Terria.OriginalSurfaceNightSpawn', 'pumpkin eye range 317..320', 'let t ← ops.nextRange (site "IL_ad5c") 317 319', 'let t ← ops.nextRange (site "IL_ad5c") 317 320'),
    ('xmas-range', 'Lean4Terria.OriginalSurfaceNightSpawn', 'xMas zombie range 331..334', 'let t ← ops.nextRange (site "IL_b6c1") 331 333', 'let t ← ops.nextRange (site "IL_b6c1") 331 334'),
    ('armed-excludes-family0', 'Lean4Terria.OriginalSurfaceNightSpawn', 'armed excluded for family 0', 'if s.canSpawnArmed && s.family != 1 && c.expertMode then', 'if s.canSpawnArmed && s.family != 0 && c.expertMode then'),
    ('armed-table', 'Lean4Terria.OriginalSurfaceNightSpawn', 'family 6 armed is 435', '| 2 => 432 | 3 => 433 | 4 => 434 | 5 => 435 | 6 => 436 | _ => 430', '| 2 => 432 | 3 => 433 | 4 => 434 | 5 => 435 | 6 => 435 | _ => 430'),
    ('livingtree-ge', 'Lean4Terria.OriginalSurfaceNightSpawn', 'living-tree gnome needs count < roll', '      if !(count > roll) then\n        ops.spawn (site "IL_755a")', '      if count < roll then\n        ops.spawn (site "IL_755a")'),
    ('livingtree-luck-10', 'Lean4Terria.OriginalSurfaceNightSpawn', 'living-tree gnome RollLuck(10)', 'if (← ops.rollLuck (site "IL_753c") (10 * 3)) == 0 then', 'if (← ops.rollLuck (site "IL_753c") 10) == 0 then'),
    ('gnome-wall-no-63', 'Lean4Terria.OriginalSurfaceNightSpawn', 'gnome wall set without 63', '  return w == 2 || w == 63 || (196 ≤ w && w ≤ 199)', '  return w == 2 || (196 ≤ w && w ≤ 199)'),
    ('fairy-roll-skipped', 'Lean4Terria.OriginalSurfaceNightSpawn', 'fairy RollLuck(500) not drawn', '  if (← ops.rollLuck "Spawner::CheckToSpawnUndergroundFairy IL_0036" 500) != 0 then return false\n', ''),
    ('halloween-after-eye', 'Lean4Terria.OriginalSurfaceNightSpawn', 'Halloween 301 after the eye roll', '  if c.halloween then\n    if (← ops.next (site "IL_ac00") 12) == 0 then\n      return .spawned [← born "IL_ac07" { typeId := 301, x := bx, y := by\' }]\n  -- IL_acd4: Demon Eye on Next(6) == 0, or on a new moon (phase 4) also on Next(2) == 0\n  let mut eye := (← ops.next (site "IL_acda") 6) == 0\n', '  -- IL_acd4: Demon Eye on Next(6) == 0, or on a new moon (phase 4) also on Next(2) == 0\n  let mut eye := (← ops.next (site "IL_acda") 6) == 0\n  if c.halloween then\n    if (← ops.next (site "IL_ac00") 12) == 0 then\n      return .spawned [← born "IL_ac07" { typeId := 301, x := bx, y := by\' }]\n'),
]

EQUIVALENT = {
    "firefly-surface-before-draw": "select is private and only reached from surfaceNight after its IL_462b stop for "
                                   "y > worldSurface; there `!(y > worldSurface)` is always true, so evaluating it before "
                                   "or after the Next(fireFlyChance) draw cannot change any draw or result.",
}



def sha(data):
    return hashlib.sha256(data).hexdigest()


def run_one(result_dir, corpus, driver, name, module, description, old, new):
    src_path = builder.REPO / (module.replace(".", "/") + ".lean")
    text = src_path.read_text()
    record = {"name": name, "module": module, "description": description, "driver": driver,
              "time": time.strftime("%Y-%m-%dT%H:%M:%S"), "sourceSha256": sha(text.encode()),
              "occurrences": text.count(old), "equivalence": EQUIVALENT.get(name)}
    if text.count(old) != 1:
        record.update(status="invalid-pattern")
        return record
    mutated = text.replace(old, new)
    tree = result_dir / name
    src = tree / (module.replace(".", "/") + ".lean")
    src.parent.mkdir(parents=True)
    src.write_text(mutated)
    record["mutatedSha256"] = sha(mutated.encode())
    out = tree / "build"
    try:
        exe = builder.build(out, driver, replacements={module: src})
    except Exception as e:
        record.update(status="build-failed", error=str(e))
        return record
    receipt = json.loads((out / "receipt.json").read_text())
    record["executableSha256"] = receipt["executable"]["sha256"]
    record["responseFileSha256"] = receipt["responseFile"]["sha256"]
    p = subprocess.run([str(exe), str(corpus)], cwd=HERE, capture_output=True, text=True, timeout=3600)
    (tree / "replay.log").write_text(p.stdout + p.stderr)
    total = [l for l in p.stdout.splitlines() if l.startswith("TOTAL")]
    first = [l for l in p.stderr.splitlines() if l.startswith("MISMATCH")][:2]
    status = "detected" if p.returncode != 0 else ("equivalent" if name in EQUIVALENT else "SURVIVED")
    record.update(status=status, exitCode=p.returncode, total=total[0] if total else None,
                  firstMismatches=[m[:300] for m in first], runtimeError=None if total else p.stderr[-400:])
    return record


def main():
    run_name, corpus = sys.argv[1], Path(sys.argv[2]).resolve()
    jobs = int(sys.argv[3]) if len(sys.argv) > 3 else 4
    only = sys.argv[4] if len(sys.argv) > 4 else None
    names = [m[0] for m in MUTANTS]
    assert len(names) == len(set(names))
    result_dir = HERE / "controls" / run_name
    result_dir.mkdir(parents=True, exist_ok=False)
    todo = [m for m in MUTANTS if not only or only in m[0]]
    results = []
    with ThreadPoolExecutor(jobs) as pool:
        for record in pool.map(lambda m: run_one(result_dir, corpus, "ReplayNight.lean", *m), todo):
            record["run"] = run_name
            results.append(record)
            with (HERE / "negative-attempts.ndjson").open("a") as f:
                f.write(json.dumps(record) + "\n")
            print(record["status"], record["name"], record.get("total") or record.get("error", "")[:150], flush=True)
    summary = {s: sum(r["status"] == s for r in results) for s in sorted({r["status"] for r in results})}
    (result_dir / "results.json").write_text(json.dumps({"corpus": str(corpus), "corpusSha256": sha(corpus.read_bytes()),
                                                         "summary": summary, "results": results}, indent=2) + "\n")
    print(summary)


if __name__ == "__main__":
    main()
