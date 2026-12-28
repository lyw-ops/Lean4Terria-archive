"""Compiled negative controls for OriginalUndergroundSpawn.lean.

Each mutant replaces exactly one occurrence of `old` by `new` in the REAL formal source, in its own
mirror tree `controls/<run>/<name>/Lean4Terria/<Module>.lean`, is built through the whole private
Lean -> C -> object -> response file -> link pipeline (build.py, own LEAN_PATH, closure
recompiled, frozen released dependencies) and then run. Every mutant runs ReplayUnderground on the native corpus. A build failure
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
from run_build import FROZEN  # noqa: E402

SPAWN, LUCK = "Lean4Terria.OriginalForestSpawn", "Lean4Terria.OriginalLuck"

MUTANTS = [
    ('fairy-range', 'Lean4Terria.OriginalUndergroundSpawn', 'fairy types 583..584', 'ops.nextRange (site "IL_7495") 583 586', 'ops.nextRange (site "IL_7495") 583 585'),
    ('fairy-ai2-0', 'Lean4Terria.OriginalUndergroundSpawn', 'fairy ai2 = 0', 'ai2 := 2, targetClosest := true', 'ai2 := 0, targetClosest := true'),
    ('fairy-no-target', 'Lean4Terria.OriginalUndergroundSpawn', 'fairy without TargetClosest', 'ai2 := 2, targetClosest := true', 'ai2 := 2, targetClosest := false'),
    ('fairy-band-rock', 'Lean4Terria.OriginalUndergroundSpawn', 'fairy band from the rock layer', '  if Float.ofInt c.y < (c.worldSurface + c.rockLayer) / 2 then return false', '  if Float.ofInt c.y < c.rockLayer then return false'),
    ('fairy-roll-250', 'Lean4Terria.OriginalUndergroundSpawn', 'fairy RollLuck(250)', 'IL_0036" 500) != 0 then return false', 'IL_0036" 250) != 0 then return false'),
    ('livingtree-no-daywall', 'Lean4Terria.OriginalUndergroundSpawn', 'living-tree gnome ignores the day wall test', '  if !c.waterTile && !(c.dayTime && c.wallAtTile ≤ 0) && c.livingTree then', '  if !c.waterTile && c.livingTree then'),
    ('livingtree-roll-10', 'Lean4Terria.OriginalUndergroundSpawn', 'living-tree gnome RollLuck(10)', '(site "IL_753c") (gnomeChance * 3)', '(site "IL_753c") gnomeChance'),
    ('gnome-no-daywall', 'Lean4Terria.OriginalUndergroundSpawn', 'gnome check without the day wall test', '  if c.dayTime && c.wallAtTile ≤ 0 then return false\n', ''),
    ('gnome-band-high', 'Lean4Terria.OriginalUndergroundSpawn', 'gnome band to 1.2 surface', 'let high := c.worldSurface * 1.100000023841858', 'let high := c.worldSurface * 1.2'),
    ('gnome-count-ge', 'Lean4Terria.OriginalUndergroundSpawn', 'gnome needs count < roll', '  if count > roll then return false', '  if count ≥ roll then return false'),
    ('worm-gold-swap', 'Lean4Terria.OriginalUndergroundSpawn', 'gold worm / worm swapped', 'return .ok (← born "IL_7fa5" 448)\n      return .ok (← born "IL_7fd6" 357)', 'return .ok (← born "IL_7fa5" 357)\n      return .ok (← born "IL_7fd6" 448)'),
    ('worm-next9', 'Lean4Terria.OriginalUndergroundSpawn', 'critter worm Next(9)', '(site "IL_7f67") 8)', '(site "IL_7f67") 9)'),
    ('mouse-next12', 'Lean4Terria.OriginalUndergroundSpawn', 'mouse Next(12)', '(site "IL_8035") 13)', '(site "IL_8035") 12)'),
    ('snail-depth-rock', 'Lean4Terria.OriginalUndergroundSpawn', 'snail only above the rock layer', '  if Float.ofInt c.y < (c.rockLayer + Float.ofInt c.maxTilesY) / 2 then\n    if (← ops.next (site "IL_80f5")', '  if Float.ofInt c.y < c.rockLayer then\n    if (← ops.next (site "IL_80f5")'),
    ('critter-limit-200', 'Lean4Terria.OriginalUndergroundSpawn', 'critters down to maxTilesY - 200', '  if c.y < c.maxTilesY - 210 then\n    if (← ops.next (site "IL_7f67")', '  if c.y < c.maxTilesY - 200 then\n    if (← ops.next (site "IL_7f67")'),
    ('dirt-worm-ignores-noworms', 'Lean4Terria.OriginalUndergroundSpawn', 'dirt giant worm ignores noWorms', '  if !c.noWorms then\n    if (← ops.next (site "IL_b8bd")', '  if true then\n    if (← ops.next (site "IL_b8bd")'),
    ('dirt-worm-next40', 'Lean4Terria.OriginalUndergroundSpawn', 'dirt giant worm Next(40)', '(site "IL_b8bd") 50)', '(site "IL_b8bd") 40)'),
    ('dirt-ice-no-161', 'Lean4Terria.OriginalUndergroundSpawn', 'dirt ice slime not on 161', '  if c.tileType == 147 || c.tileType == 161 then return ← born "IL_bb10" 147', '  if c.tileType == 147 then return ← born "IL_bb10" 147'),
    ('slime-yellow-red', 'Lean4Terria.OriginalUndergroundSpawn', 'basic slime -9 / -8 swapped', 'IL_00b8" 5) == 0 then return -9', 'IL_00b8" 5) == 0 then return -8'),
    ('underground-boundary-200', 'Lean4Terria.OriginalUndergroundSpawn', 'underworld rows from maxTilesY - 200', '  if c.y > c.maxTilesY - 190 then', '  if c.y > c.maxTilesY - 200 then'),
    ('shelly-next50', 'Lean4Terria.OriginalUndergroundSpawn', '217 on Next(50)', '(site "IL_be76") 60)', '(site "IL_be76") 50)'),
    ('cavern-worm-ignores-noworms', 'Lean4Terria.OriginalUndergroundSpawn', 'cavern giant worm ignores noWorms', '  if !c.noWorms then\n    if (← ops.next (site "IL_c135")', '  if true then\n    if (← ops.next (site "IL_c135")'),
    ('mother-black-swap', 'Lean4Terria.OriginalUndergroundSpawn', 'mother / black slime swapped', 'return .ok (← born "IL_c2da" (-6))\n    return .ok (← born "IL_c308" 16)', 'return .ok (← born "IL_c2da" 16)\n    return .ok (← born "IL_c308" (-6))'),
    ('black-next3', 'Lean4Terria.OriginalUndergroundSpawn', 'black slime Next(3)', '(site "IL_c326") 4)', '(site "IL_c326") 3)'),
    ('cavern-split-inverted', 'Lean4Terria.OriginalUndergroundSpawn', 'cavern halves inverted', '(site "IL_c3e3") 2) == 0 then', '(site "IL_c3e3") 2) != 0 then'),
    ('merchant-candle-ignored', 'Lean4Terria.OriginalUndergroundSpawn', 'skeleton merchant under a Shadow Candle', '35) == 0 && !c.zoneShadowCandle && !c.waterTile then', '35) == 0 && !c.waterTile then'),
    ('merchant-count-ignored', 'Lean4Terria.OriginalUndergroundSpawn', 'skeleton merchant ignores the count', '    if (← ops.countNPCs 453) == 0 then return', '    if true then return'),
    ('nymph-next70', 'Lean4Terria.OriginalUndergroundSpawn', 'Nymph Next(70)', '(site "IL_c44f") 80)', '(site "IL_c44f") 70)'),
    ('tim-depth-rock', 'Lean4Terria.OriginalUndergroundSpawn', 'Tim below the rock layer', '  if Float.ofInt c.y > (c.rockLayer + Float.ofInt c.maxTilesY) / 2 then\n', '  if Float.ofInt c.y > c.rockLayer then\n'),
    ('tim-offensive-ignored', 'Lean4Terria.OriginalUndergroundSpawn', 'Tim second roll for everyone', '    if !tim && c.offensiveToTim then', '    if !tim then'),
    ('marble-roll-inverted', 'Lean4Terria.OriginalUndergroundSpawn', 'marble on Next(4) == 0', '(site "IL_c578") 4) != 0 then', '(site "IL_c578") 4) == 0 then'),
    ('granite-swap', 'Lean4Terria.OriginalUndergroundSpawn', 'granite 483 / 482 swapped', 'return ← born "IL_c65f" 483\n      return ← born "IL_c690" 482', 'return ← born "IL_c65f" 482\n      return ← born "IL_c690" 483'),
    ('granite-any-ignored', 'Lean4Terria.OriginalUndergroundSpawn', 'granite elemental without AnyNPCs', '        if !(← ops.anyNPCs 483) then return', '        if true then return'),
    ('ghost-noworms-ignored', 'Lean4Terria.OriginalUndergroundSpawn', 'Halloween ghost ignores noWorms', '  if !c.noWorms && c.halloween then', '  if c.halloween then'),
    ('miner-next25', 'Lean4Terria.OriginalUndergroundSpawn', 'undead miner Next(25)', '(site "IL_c849") 20)', '(site "IL_c849") 25)'),
    ('ice-cavern-swap', 'Lean4Terria.OriginalUndergroundSpawn', 'ice 185 / 167 swapped', 'return ← born "IL_c8ce" 185\n    return ← born "IL_c8ff" 167', 'return ← born "IL_c8ce" 167\n    return ← born "IL_c8ff" 185'),
    ('cavern-monster-order', 'Lean4Terria.OriginalUndergroundSpawn', 'cavern monster index draws reversed', '    let a ← ops.next (site "IL_c962") 2\n    let b ← ops.next (site "IL_c96d") 3\n', '    let b ← ops.next (site "IL_c96d") 3\n    let a ← ops.next (site "IL_c962") 2\n'),
    ('halloween-skeleton-range', 'Lean4Terria.OriginalUndergroundSpawn', 'Halloween skeletons 322..323', 'ops.nextRange (site "IL_ca0c") 322 325', 'ops.nextRange (site "IL_ca0c") 322 324'),
    ('expert-450-reachable', 'Lean4Terria.OriginalUndergroundSpawn', 'expert armed skeleton 450 on 1 (the C# intent)', '      if (← ops.next (site "IL_ca52") 4) == 0 then return ← born "IL_ca87" 449\n      return ← born "IL_cb22" 452', '      let v ← ops.next (site "IL_ca52") 4\n      if v == 0 then return ← born "IL_ca87" 449\n      if v == 1 then return ← born "IL_cabc" 450\n      if v == 2 then return ← born "IL_caf1" 451\n      return ← born "IL_cb22" 452'),
    ('skeleton-small-big', 'Lean4Terria.OriginalUndergroundSpawn', 'skeleton -47 / -46 swapped', '(0, "IL_cb43", "IL_cb7e", 21, "IL_cb71", "IL_cbac", -47, "IL_cbda", -46, "")', '(0, "IL_cb43", "IL_cb7e", 21, "IL_cb71", "IL_cbac", -46, "IL_cbda", -47, "")'),
    ('skeleton-roll-inverted', 'Lean4Terria.OriginalUndergroundSpawn', 'skeleton base on Next(3) == 0', '  if (← ops.next (site rollIl) 3) != 0 then return ← born baseIl base', '  if (← ops.next (site rollIl) 3) == 0 then return ← born baseIl base'),
    ('bat-ice-no-162', 'Lean4Terria.OriginalUndergroundSpawn', 'ice bat not on 162', '  if c.tileType == 147 || c.tileType == 161 || c.tileType == 162 then\n    return .ok (← born "IL_d012" 150)', '  if c.tileType == 147 || c.tileType == 161 then\n    return .ok (← born "IL_d012" 150)'),
    ('hive-wall-not-boundary', 'Lean4Terria.OriginalUndergroundSpawn', 'hive wall 86 not a boundary', '  else if c.wallType == 86 then some ("IL_87b3", "hive wall")\n', '\n'),
    ('jungle-tile-not-boundary', 'Lean4Terria.OriginalUndergroundSpawn', 'jungle tile 60 not a boundary', '  if t == 60 then some ("IL_7e7f", "jungle tile")\n  else none', '  none'),
    ('critters-before-gnome', 'Lean4Terria.OriginalUndergroundSpawn', 'underground critters before the gnome check', '  if ← checkGnomes ops c !c.waterTile then return .ok (← born "IL_75dd" 624)\n', '  if c.y < c.maxTilesY - 210 then\n    if (← ops.next (site "IL_7f67") 8) == 0 then\n      return .ok (← born "IL_7fd6" 357)\n  if ← checkGnomes ops c !c.waterTile then return .ok (← born "IL_75dd" 624)\n'),
    ('spider-scan-inclusive', 'Lean4Terria.OriginalUndergroundSpawn', 'spider scan includes x + r / y + r', '    for i in [0:(2 * r).toNat] do\n      for j in [0:(2 * r).toNat] do', '    for i in [0:(2 * r + 1).toNat] do\n      for j in [0:(2 * r + 1).toNat] do'),
    ('spider-scan-range', 'Lean4Terria.OriginalUndergroundSpawn', 'spider radius Next(5, 16)', 'ops.nextRange s!"{s} IL_0368" 5 15', 'ops.nextRange s!"{s} IL_0368" 5 16'),
    ('spider-player-check-dropped', 'Lean4Terria.OriginalUndergroundSpawn', 'spider: no player-tile check', '  return c.wallAt c.pX c.pY == 62\n', '  return false\n'),
    ('spider-next8-shortcircuit', 'Lean4Terria.OriginalUndergroundSpawn', 'stylist Next(8) only when deep', '  if onWall then\n    roll :=', '  if onWall && deep then\n    roll :='),
    ('stylist-saved-ignored', 'Lean4Terria.OriginalUndergroundSpawn', 'stylist ignores savedStylist', '  if roll && deep && !c.savedStylist then', '  if roll && deep then'),
]

EQUIVALENT = {
    "gnome-no-daywall": "CheckToSpawnUndergroundGnomes IL_00a6 rejects a wall <= 0 by day, after every draw of the method; "
                        "Tile.wall is an unsigned 16-bit value, so wall <= 0 means wall == 0, and the following wall-set test "
                        "(2, 63, 196..199) rejects wall 0 as well: removing the day test changes no draw and no result.",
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
        exe = builder.build(out, driver, replacements={**FROZEN, module: src})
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
        for record in pool.map(lambda m: run_one(result_dir, corpus, "ReplayUnderground.lean", *m), todo):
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
