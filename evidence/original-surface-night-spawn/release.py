"""Freeze: fresh private build (frozen copies of the two dependencies), positive run, hashes, RELEASE.json.
    python3 -I release.py CAPTURE_DIR"""
from pathlib import Path
import hashlib, json, subprocess, sys
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build as builder  # noqa: E402
REPO = builder.REPO
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
rel = lambda p: str(Path(p).resolve().relative_to(REPO))

def main():
    capture = (HERE / sys.argv[1]).resolve(); corpus = capture / "native.json"
    frozen = {m: HERE / "frozen-deps/Lean4Terria" / (m.split(".")[-1] + ".lean")
              for m in ("Lean4Terria.OriginalForestSpawn", "Lean4Terria.OriginalCandleBuffs")}
    exe = builder.build(HERE / "build-release", "ReplayNight.lean", replacements=frozen)
    log = HERE / "positive-release.log"; assert not log.exists()
    p = subprocess.run([str(exe), str(corpus)], cwd=HERE, capture_output=True, text=True)
    log.write_text(p.stdout + p.stderr); assert p.returncode == 0
    total = [l for l in p.stdout.splitlines() if l.startswith("TOTAL")][0]
    ils = {}
    for d, names in ((REPO / ".lake/original-spawn-luck/dump-9vsft6_v/il", ("Spawner.SpawnAnNPC", "Spawner.GetZombieSettings", "Spawner.GetGnomeChance",
                       "Spawner.CheckToSpawnUndergroundFairy", "Spawner.CheckToSpawnUndergroundGnomes", "Spawner.SetSpawnFlags", "Luck.")),
                     (HERE / "dump-gncha3g8/il", ("NPC.NewNPC", "NPC.NewNPCInstanceInSlot", "NPC.CountNPCS", "NPC.AnyHelpfulFairies", "NPC.get_TooWindyForButterflies"))):
        for f in sorted(d.iterdir()):
            if f.name.startswith(names): ils[rel(f)] = sha(f)
    neg = {r: json.loads((HERE / f"controls/{r}/results.json").read_text())["summary"] for r in ("first", "final")}
    tracked = [REPO / "Lean4Terria/OriginalSurfaceNightSpawn.lean", *frozen.values()]
    tracked += [HERE / n for n in ("NightProbe.cs", "Dump.cs", "dump.py", "capture.py", "safeio.py", "build.py", "negatives.py",
                                   "release.py", "ReplayNight.lean", "tools/night_reach.py", "tools/ilview.py", "INTERFACE.md",
                                   "REPORT.md", "negative-attempts.ndjson")]
    tracked += sorted(HERE.glob("*.log")) + [corpus, capture / "input-integrity.json", HERE / "capture-lpqw407q/native.json"]
    tracked += [REPO / k for k in ils] + sorted((HERE / "controls").glob("*/results.json"))
    tracked += [HERE / "build-release/receipt.json", HERE / "build-release/link.rsp"]
    (HERE / "source-sha256.json").write_text(json.dumps({rel(q): sha(q) for q in tracked}, indent=2) + "\n")
    receipt = json.loads((HERE / "build-release/receipt.json").read_text())
    release = {
        "status": "RELEASE",
        "scope": "SpawnAnNPC IL_45d5..end for a non-friendly night spawn on a surface tile (ordinary dry inland forest selection) "
                 "with typed boundaries; GetZombieSettings after its entry draw. Not actors/allocator/caller; not whole game.",
        "sourceOriginalDesktopSha256": json.loads(corpus.read_text())["desktopSha256"],
        "formalSource": {"Lean4Terria/OriginalSurfaceNightSpawn.lean": sha(REPO / "Lean4Terria/OriginalSurfaceNightSpawn.lean"),
                         "earlyInterfaceSha256": "8f76672330293b241b242fdaabb5ae4642a88f40a1d5afb9d0ba2b18ef9ef0c7"},
        "frozenDependencies": {rel(v): sha(v) for v in frozen.values()},
        "originalMethodIdentity": ils,
        "privateBuild": {"receipt": rel(HERE / "build-release/receipt.json"), "receiptSha256": sha(HERE / "build-release/receipt.json"),
                         "executableSha256": receipt["executable"]["sha256"], "responseFileSha256": receipt["responseFile"]["sha256"],
                         "closure": {m["module"]: {k: m[k] for k in ("sourceSha256", "oleanSha256", "cSha256", "objectSha256")} for m in receipt["modules"]}},
        "positive": {"corpus": rel(corpus), "corpusSha256": sha(corpus), "result": total},
        "negatives": {"first": neg["first"], "final": neg["final"], "allAttempts": "negative-attempts.ndjson",
                      "priorSpawnLuckNocturnalSurvived": "unchanged (friendly site IL_34e4 outside this leaf)"},
        "artifacts": {n: sha(HERE / n) for n in ("INTERFACE.md", "REPORT.md", "source-sha256.json")},
    }
    (HERE / "RELEASE.json").write_text(json.dumps(release, indent=2) + "\n")
    print(total, neg)

if __name__ == "__main__":
    main()
