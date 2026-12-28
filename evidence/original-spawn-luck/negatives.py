"""Compiled negative controls for OriginalForestSpawn.lean / OriginalLuck.lean.

Each mutant replaces exactly one occurrence of `old` by `new` in the REAL formal source, in its own
mirror tree `controls/<run>/<name>/Lean4Terria/<Module>.lean`, is built through the whole private
Lean -> C -> object -> response file -> link pipeline (build.py, own LEAN_PATH, closure
recompiled) and then run. Unit mutants run ReplayUnits on the native unit corpus. A build failure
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
    # Luck consumers
    ("rollLuck-lucky-inner-swapped", SPAWN, "lucky RollLuck uses Next(range, range*2)",
     "    if (← nextFloat s!\"{site} NextFloat\") < luck then\n      return ← nextN site (← nextR s!\"{site} inner\" (idiv range 2) range)\n  if luck < 0 then\n    if (← nextFloat s!\"{site} NextFloat\") < -luck then\n      return ← nextN site (← nextR s!\"{site} inner\" range (range * 2))\n  nextN site range\n\n/-- `Luck.RollBadLuck",
     "    if (← nextFloat s!\"{site} NextFloat\") < luck then\n      return ← nextN site (← nextR s!\"{site} inner\" range (range * 2))\n  if luck < 0 then\n    if (← nextFloat s!\"{site} NextFloat\") < -luck then\n      return ← nextN site (← nextR s!\"{site} inner\" range (range * 2))\n  nextN site range\n\n/-- `Luck.RollBadLuck"),
    ("rollLuck-no-float-draw", SPAWN, "lucky RollLuck skips NextFloat",
     "def rollLuck (site : String) (luck : Float32) (range : Int) : M Int := do\n  if luck > 0 then\n    if (← nextFloat s!\"{site} NextFloat\") < luck then",
     "def rollLuck (site : String) (luck : Float32) (range : Int) : M Int := do\n  if luck > 0 then\n    if (0 : Float32) < luck then"),
    ("rollLuck-unlucky-sign", SPAWN, "unlucky RollLuck compares with luck instead of -luck",
     "def rollLuck (site : String) (luck : Float32) (range : Int) : M Int := do\n  if luck > 0 then\n    if (← nextFloat s!\"{site} NextFloat\") < luck then\n      return ← nextN site (← nextR s!\"{site} inner\" (idiv range 2) range)\n  if luck < 0 then\n    if (← nextFloat s!\"{site} NextFloat\") < -luck then",
     "def rollLuck (site : String) (luck : Float32) (range : Int) : M Int := do\n  if luck > 0 then\n    if (← nextFloat s!\"{site} NextFloat\") < luck then\n      return ← nextN site (← nextR s!\"{site} inner\" (idiv range 2) range)\n  if luck < 0 then\n    if (← nextFloat s!\"{site} NextFloat\") < luck then"),
    ("rollLuck-le", SPAWN, "lucky RollLuck uses <=",
     "def rollLuck (site : String) (luck : Float32) (range : Int) : M Int := do\n  if luck > 0 then\n    if (← nextFloat s!\"{site} NextFloat\") < luck then",
     "def rollLuck (site : String) (luck : Float32) (range : Int) : M Int := do\n  if luck > 0 then\n    if (← nextFloat s!\"{site} NextFloat\") ≤ luck then"),
    ("rollBadLuck-mirror-lost", SPAWN, "RollBadLuck behaves like RollLuck when lucky",
     "def rollBadLuck (site : String) (luck : Float32) (range : Int) : M Int := do\n  if luck > 0 then\n    if (← nextFloat s!\"{site} NextFloat\") < luck then\n      return ← nextN site (← nextR s!\"{site} inner\" range (range * 2))",
     "def rollBadLuck (site : String) (luck : Float32) (range : Int) : M Int := do\n  if luck > 0 then\n    if (← nextFloat s!\"{site} NextFloat\") < luck then\n      return ← nextN site (← nextR s!\"{site} inner\" (idiv range 2) range)"),
    ("extreme-lucky-x5", SPAWN, "RollBadLuckExtreme lucky Next(range*5)",
     "if (← nextFloat s!\"{site} NextFloat\") < luck then return ← nextN site (range * 10)",
     "if (← nextFloat s!\"{site} NextFloat\") < luck then return ← nextN site (range * 5)"),
    ("extreme-unlucky-div5", SPAWN, "RollBadLuckExtreme unlucky Next(range/5)",
     "def rollBadLuckExtreme (site : String) (luck : Float32) (range : Int) : M Int := do\n  if luck > 0 then\n    if (← nextFloat s!\"{site} NextFloat\") < luck then return ← nextN site (range * 10)\n  if luck < 0 then\n    if (← nextFloat s!\"{site} NextFloat\") < -luck then return ← nextN site (idiv range 10)",
     "def rollBadLuckExtreme (site : String) (luck : Float32) (range : Int) : M Int := do\n  if luck > 0 then\n    if (← nextFloat s!\"{site} NextFloat\") < luck then return ← nextN site (range * 10)\n  if luck < 0 then\n    if (← nextFloat s!\"{site} NextFloat\") < -luck then return ← nextN site (idiv range 5)"),
    ("onlyBad-inner-swapped", SPAWN, "RollOnlyBadLuck uses Next(range, range*2)",
     "def rollOnlyBadLuck (site : String) (luck : Float32) (range : Int) : M Int := do\n  if luck < 0 then\n    if (← nextFloat s!\"{site} NextFloat\") < -luck then\n      return ← nextN site (← nextR s!\"{site} inner\" (idiv range 2) range)",
     "def rollOnlyBadLuck (site : String) (luck : Float32) (range : Int) : M Int := do\n  if luck < 0 then\n    if (← nextFloat s!\"{site} NextFloat\") < -luck then\n      return ← nextN site (← nextR s!\"{site} inner\" range (range * 2))"),
    ("onlyBadExtreme-next-instead-of-minus1", SPAWN, "RollOnlyBadLuckExtreme falls back to Next(range)",
     "    if (← nextFloat s!\"{site} NextFloat\") < -luck then return ← nextN site (idiv range 10)\n  return -1",
     "    if (← nextFloat s!\"{site} NextFloat\") < -luck then return ← nextN site (idiv range 10)\n  nextN site range"),
    ("onlyBadExtreme-always-draws", SPAWN, "RollOnlyBadLuckExtreme draws the float for any luck",
     "def rollOnlyBadLuckExtreme (site : String) (luck : Float32) (range : Int) : M Int := do\n  if luck < 0 then\n    if (← nextFloat s!\"{site} NextFloat\") < -luck then return ← nextN site (idiv range 10)",
     "def rollOnlyBadLuckExtreme (site : String) (luck : Float32) (range : Int) : M Int := do\n  let f ← nextFloat s!\"{site} NextFloat\"\n  if luck < 0 then\n    if f < -luck then return ← nextN site (idiv range 10)"),
    # GetSpawnRate bad luck
    ("spawnrate-085-to-080", SPAWN, "bad-luck spawn rate * 0.8", "sr := truncF32 (i2f sr * (0.85 : Float32))", "sr := truncF32 (i2f sr * (0.8 : Float32))"),
    ("spawnrate-115-to-120", SPAWN, "bad-luck max spawns * 1.2", "ms := truncF32 (i2f ms * (1.15 : Float32))", "ms := truncF32 (i2f ms * (1.2 : Float32))"),
    ("spawnrate-badluck-when-friendly", SPAWN, "bad-luck roll also when friendly", "  if !friendly then\n    if (← rollOnlyBadLuckExtreme", "  if true then\n    if (← rollOnlyBadLuckExtreme"),
    ("spawnrate-roll-ne0", SPAWN, "bad-luck applied when the roll is non-zero", "s!\"{s} IL_0e61\" p.luck 50) == 0 then", "s!\"{s} IL_0e61\" p.luck 50) != 0 then"),
    ("spawnrate-roll-skipped", SPAWN, "bad-luck roll not made", "    if (← rollOnlyBadLuckExtreme s!\"{s} IL_0e61\" p.luck 50) == 0 then", "    if false then"),
    ("nocturnal-plain-next", SPAWN, "IL_34e4 nocturnal roll ignores luck", "let nocturnal ← rollBadLuckExtreme s!\"{s} IL_34e4\" p.luck 100", "let nocturnal ← nextN s!\"{s} IL_34e4\" 100"),
    # marble / granite flags
    ("marble-sets-granite", SPAWN, "scan: marble also sets nearGranite", "          if c.type == 367 then nearMarble := true\n          if c.type == 368 then nearGranite := true\n          j := j + stepY\n        i := i + step\n",
     "          if c.type == 367 then nearGranite := true\n          if c.type == 368 then nearGranite := true\n          j := j + stepY\n        i := i + step\n"),
    ("direct-tile-swapped", SPAWN, "spawn tile 367 sets nearGranite", "  let mut nearMarble := t.type == 367\n  let mut nearGranite := t.type == 368", "  let mut nearMarble := t.type == 368\n  let mut nearGranite := t.type == 367"),
    ("player-tile-skipped", SPAWN, "player tile not checked", "    nearMarble := pt.type == 367\n    nearGranite := pt.type == 368\n", "    nearMarble := pt.type == 367 && false\n    nearGranite := pt.type == 368 && false\n"),
    ("second-scan-ignores-granite", SPAWN, "player-centred scan ignores granite", "          if c.type == 367 then nearMarble := true\n          if c.type == 368 then nearGranite := true\n          j := j + stepY\n        i2 := i2 + step2",
     "          if c.type == 367 then nearMarble := true\n          j := j + stepY\n        i2 := i2 + step2"),
    ("early-marble-guard", SPAWN, "the old top-of-method marble/granite stop reinstated",
     "  -- flags are not read here: their only reads (IL_c568, IL_c605) lie behind the cavern guard below.\n",
     "  -- flags are not read here: their only reads (IL_c568, IL_c605) lie behind the cavern guard below.\n  if f.nearMarble || f.nearGranite then unsupported s!\"{s}: marble or granite nearby\"\n"),
    ("luck-rejected", SPAWN, "the old luck != 0 rejection reinstated", "  if !p.active || p.dead then return .notEligible\n",
     "  if p.luck != 0 then unsupported \"luck ≠ 0\"\n  if !p.active || p.dead then return .notEligible\n"),
    # producer
    ("horseshoe-004", LUCK, "horseshoe bonus 0.04", "if isLocal && a.luckyHorseshoe then b := b + 0.05", "if isLocal && a.luckyHorseshoe then b := b + 0.04"),
    ("bonus-ignores-local", LUCK, "bonuses also for remote players", "  if isLocal && a.luckyCoin then b := b + 0.05", "  if a.luckyCoin then b := b + 0.05"),
    ("bonus-order", LUCK, "clover added last", "  if isLocal && a.luckyClover then b := b + 0.03\n", ""),
    ("kite-times", LUCK, "kite luck * 0.1 * (1/3)", "(Float.ofNat f.kiteLuckLevel.toNat).toFloat32 * 0.1 / 3", "(Float.ofNat f.kiteLuckLevel.toNat).toFloat32 * (0.1 / 3)"),
    ("mirror-020", LUCK, "broken mirror -0.2", "if f.brokenMirrorBadLuck then luck := luck - 0.25", "if f.brokenMirrorBadLuck then luck := luck - 0.2"),
    ("coin-threshold-single", LUCK, "coin 24.9 compared in Single", "else if coinLuck.toFloat > 24.9 then 0.1", "else if coinLuck > 24.9 then 0.1"),
    ("ladybug-bad-sign", LUCK, "bad ladybug luck sign flipped", "else if timeLeft < 0 then -(Float.ofInt timeLeft).toFloat32", "else if timeLeft < 0 then (Float.ofInt timeLeft).toFloat32"),
    ("recalc-order", LUCK, "equipment bonus added before the potion", "  luck := luck + (Float.ofNat f.luckPotion.toNat).toFloat32 * 0.1\n", "  luck := luck + f.equipmentBasedLuckBonus - f.equipmentBasedLuckBonus + (Float.ofNat f.luckPotion.toNat).toFloat32 * 0.1\n"),
]

EQUIVALENT = {
    "coin-threshold-single": "24.9f = 24.899999618530273 < 24.9 < 24.900001525878906 = nextUp(24.9f): for every Single c, "
                             "(double)c > 24.9 iff c >= nextUp(24.9f) iff c > 24.9f. No input can separate the two.",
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
        for record in pool.map(lambda m: run_one(result_dir, corpus, "ReplayUnits.lean", *m), todo):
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
