"""Freeze: fresh private builds (frozen copies of the released dependencies), positive corpus run, the two
natural Main-A cases, hashes, source-sha256.json and RELEASE.json.
    python3 -I release.py CAPTURE_DIR"""
from pathlib import Path
import hashlib, json, subprocess, sys
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build as builder  # noqa: E402
from run_build import FROZEN  # noqa: E402
REPO = builder.REPO
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
rel = lambda p: str(Path(p).resolve().relative_to(REPO))
DEATH = REPO / ".lake/original-player-death-client"
NATURAL = [("night_surface_spawn", DEATH / "run-night_surface_spawn-9bah5fu0", 49),
           ("night_zombie_contact", DEATH / "run-night_zombie_contact-5uufioe9", 38)]
# Original CIL read for this leaf (explicit list: some dump copies are iCloud-evicted; the
# SetSpawnFlagsForChosenTile copy below has the same hash as the release-bound one, 96622e48…)
LUCK_IL = REPO / ".lake/original-spawn-luck/dump-9vsft6_v/il"
IL = [LUCK_IL / n for n in (
    "Spawner.SpawnAnNPC-100679344.il", "Spawner.CheckToSpawnUndergroundFairy-100679373.il",
    "Spawner.CheckToSpawnUndergroundGnomes-100679370.il", "Spawner.GetGnomeChance-100679353.il",
    "Spawner.GetBasicSlimeToSpawn-100679366.il", "Spawner.CheckToSpawnRockGolem-100679372.il",
    "Spawner.CheckToSpawnSpider-100679371.il", "Spawner.SpawnNPC-100679345.il", "Spawner.SetSpawnFlags-100679335.il",
    "Spawner.GetZombieSettings-100679364.il")] + [
    REPO / ".lake/original-surface-night-spawn/dump-gncha3g8/il/Spawner.SetSpawnFlagsForChosenTile-100679343.il"]


def run(cmd, log):
    assert not log.exists(), log
    p = subprocess.run([str(c) for c in cmd], cwd=HERE, capture_output=True, text=True, timeout=3600)
    log.write_text(p.stdout + p.stderr)
    assert p.returncode == 0, log
    return [l for l in p.stdout.splitlines() if l.startswith("TOTAL")][0]


def main():
    capture = (HERE / sys.argv[1]).resolve(); corpus = capture / "native.json"
    exe = builder.build(HERE / "build-release", "ReplayUnderground.lean", replacements=FROZEN)
    total = run([exe, corpus], HERE / "positive-release.log")
    u49 = builder.build(HERE / "build-release-natural", "Update49.lean", replacements=FROZEN)
    natural = {}
    for name, d, tick in NATURAL:
        natural[f"{name} update {tick}"] = {
            "run": rel(d), "worldSha256": sha(d / "world.wld"), "nativeSha256": sha(d / "native.json"),
            "result": run([u49, d / "world.wld", d / "native.json", corpus, tick], HERE / f"natural-release-{name}-{tick}.log"),
            "log": f"natural-release-{name}-{tick}.log"}
    ils = {rel(f): sha(f) for f in IL}
    neg = {r: json.loads((HERE / f"controls/{r}/results.json").read_text())["summary"]
           for r in sorted(p.name for p in (HERE / "controls").iterdir() if (p / "results.json").exists())}
    tracked = [REPO / "Lean4Terria/OriginalUndergroundSpawn.lean", *FROZEN.values()]
    tracked += [HERE / n for n in ("UndergroundProbe.cs", "capture.py", "safeio.py", "build.py", "run_build.py", "negatives.py",
                                   "release.py", "ReplayUnderground.lean", "Update49.lean", "tools/night_reach.py", "tools/ilview.py",
                                   "reach-statics.txt", "INTERFACE.md", "REPORT.md", "negative-attempts.ndjson")]
    tracked += sorted(HERE.glob("*.log")) + [corpus, capture / "input-integrity.json"]
    tracked += [REPO / k for k in ils] + sorted((HERE / "controls").glob("*/results.json"))
    for b in ("build-release", "build-release-natural"):
        tracked += [HERE / b / "receipt.json", HERE / b / "link.rsp"]
    (HERE / "source-sha256.json").write_text(json.dumps({rel(q): sha(q) for q in tracked}, indent=2) + "\n")
    receipt = json.loads((HERE / "build-release/receipt.json").read_text())
    nat_receipt = json.loads((HERE / "build-release-natural/receipt.json").read_text())
    release = {
        "status": "RELEASE",
        "scope": "SpawnAnNPC IL_45d5..end for a non-friendly spawn below the surface, day and night, in an ordinary pre-hardmode "
                 "forest underground (dirt and cavern layers) with typed boundaries; plus SetSpawnFlagsForChosenTile IL_0312..IL_03f2 "
                 "(spiderScan) and SpawnAnNPC IL_107e..IL_11c9 (spiderBranch). Not actors/allocator/caller; not whole game.",
        "sourceOriginalDesktopSha256": json.loads(corpus.read_text())["desktopSha256"],
        "formalSource": {"Lean4Terria/OriginalUndergroundSpawn.lean": sha(REPO / "Lean4Terria/OriginalUndergroundSpawn.lean")},
        "frozenDependencies": {rel(v): sha(v) for v in FROZEN.values()},
        "originalMethodIdentity": ils,
        "privateBuild": {"receipt": rel(HERE / "build-release/receipt.json"), "receiptSha256": sha(HERE / "build-release/receipt.json"),
                         "executableSha256": receipt["executable"]["sha256"], "responseFileSha256": receipt["responseFile"]["sha256"],
                         "closure": {m["module"]: {k: m[k] for k in ("sourceSha256", "oleanSha256", "cSha256", "objectSha256")} for m in receipt["modules"]}},
        "positive": {"corpus": rel(corpus), "corpusSha256": sha(corpus), "result": total},
        "naturalMainACases": {"build": {"receipt": rel(HERE / "build-release-natural/receipt.json"),
                                        "executableSha256": nat_receipt["executable"]["sha256"]}, **natural},
        "negatives": {**neg, "allAttempts": "negative-attempts.ndjson"},
        "artifacts": {n: sha(HERE / n) for n in ("INTERFACE.md", "REPORT.md", "source-sha256.json")},
    }
    (HERE / "RELEASE.json").write_text(json.dumps(release, indent=2) + "\n")
    print(total, natural, neg)


if __name__ == "__main__":
    main()
