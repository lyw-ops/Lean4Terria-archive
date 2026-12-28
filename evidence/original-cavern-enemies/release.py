"""Freeze stages 1 + 2 (Cave Bat, Granite Elemental): fresh private builds of ReplayCavern and ReplayGranite from
frozen-src + the formal source, every corpus replayed, hashes, source-sha256.json and RELEASE.json. Only negative-control
runs made on the current formal source count (older runs are listed as earlierSourceRuns).
python3 -I release.py BAT_MIXED BAT_FLIGHT BAT_LOOT G_NATURAL G_MIXED G_FLIGHT G_LOOT G_EXPERT A_RUN_DIR   (capture dirs)"""
from pathlib import Path
import hashlib, json, subprocess, sys
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build as builder  # noqa: E402
REPO = builder.REPO
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
rel = lambda p: str(Path(p).resolve().relative_to(REPO.resolve()))
FORMAL = REPO / "Lean4Terria/OriginalCavernEnemies.lean"
IL = HERE / "dump-axty8uro/il"
METHODS = ["NPC.AI-100664746.il", "NPC.UpdateNPC-100664989.il", "NPC.UpdateCollision-100665040.il",
           "NPC.Collision_DecideFallThroughPlatforms-100665054.il", "NPC.Collision_MoveNormal-100665046.il",
           "NPC.Collision_MoveWhileDry-100665042.il", "NPC.Collision_MoveSlopesAndStairFall-100665044.il",
           "NPC.Collision_WalkDownSlopes-100665059.il", "NPC.UpdateNPC_UpdateGravity-100665015.il",
           "NPC.FindFrame-100664867.il", "NPC.CheckActive-100664887.il", "NPC.HitEffect-100664969.il",
           "NPC.StrikeNPC_Inner-100664965.il", "NPC.checkDead-100664890.il", "NPC.NPCLoot-100664901.il",
           "Gore.NewGore-100663727.il", "Dust.NewDust-100666267.il", "Item.RollAPrefix-100665179.il",
           "Item.Prefix-100665170.il", "ItemDropDatabase.Populate-100673794.il", "NPC.SetDefaults-100664717.il"]
EXTRA_IL = ["dump2-8wpc3sl0/il-fna/Vector2.Normalize-100667244.il", "dump2-8wpc3sl0/il-fna/Vector2.Length-100667242.il",
            "dump2-8wpc3sl0/il-fna/Vector2.op_Division-100667308.il", "dump2-8wpc3sl0/il-fna/Vector2.op_Multiply-100667305.il",
            "dump2-8wpc3sl0/il-exe/WorldGen.IsTileLoaded-100667740.il", "dump2-8wpc3sl0/il-exe/Entity.get_Center-100663684.il",
            "dump2-tx1dcid1/il-exe/WorldFile.LoadHeader-100668884.il", "dump2-tx1dcid1/il-exe/WorldFile.LoadWorldTiles-100668886.il",
            "dump2-1kfczdmp/il-exe/Sets.PostSetupContent-100681130.il", "dump2-8wpc3sl0/sha256.txt"]


def run(exe, corpus, log, extra=()):
    assert not log.exists(), log
    p = subprocess.run([str(exe), str(corpus), *map(str, extra)], cwd=HERE, capture_output=True, text=True, timeout=7200)
    log.write_text(p.stdout + p.stderr)
    assert p.returncode == 0, log
    return [l for l in p.stdout.splitlines() if l.startswith("TOTAL")][0]


def main():
    keys = ("bat-mixed", "bat-flight", "bat-loot", "granite-natural", "granite-mixed", "granite-flight", "granite-loot", "granite-expert")
    corpora = {k: (HERE / v / "native.json").resolve() for k, v in zip(keys, sys.argv[1:9])}
    a_run = Path(sys.argv[9]).resolve()
    natural_args = (a_run / "world.wld", a_run / "native.json")
    common = dict(replacements={"Lean4Terria.OriginalCavernEnemies": FORMAL}, roots=("Lean4Terria.OriginalCavernEnemies",),
                  source_root=HERE / "frozen-src", jobs=4)
    exes = {"bat": builder.build(HERE / "build-release2-bat", "ReplayCavern.lean", **common),
            "granite": builder.build(HERE / "build-release2-granite", "ReplayGranite.lean", **common)}
    results = {}
    for k, c in corpora.items():
        extra = natural_args if k == "granite-natural" else ()
        results[k] = {"corpus": rel(c), "corpusSha256": sha(c), "args": {rel(x): sha(x) for x in extra},
                      "result": run(exes[k.split("-")[0]], c, HERE / f"positive-release2-{k}.log", extra)}
    ils = {rel(IL / m): sha(IL / m) for m in METHODS} | {rel(HERE / m): sha(HERE / m) for m in EXTRA_IL}
    formal_sha = sha(FORMAL)
    neg, stale = {}, []
    for p in sorted((HERE / "controls").iterdir()):
        if not (p / "results.json").exists():
            continue
        data = json.loads((p / "results.json").read_text())
        if all(r.get("sourceSha256") == formal_sha for r in data["results"]):
            neg[p.name] = data["summary"]
        else:
            stale.append(p.name)
    frozen = sorted((HERE / "frozen-src").rglob("*.lean"))
    tracked = [FORMAL, *frozen] + [HERE / n for n in (
        "EnemyProbe.cs", "GraniteProbe.cs", "Dump.cs", "dump.py", "Dump2.cs", "dump2.py", "capture.py", "safeio.py", "xnb_size.py",
        "build.py", "run_build.py", "negatives.py", "release.py", "ReplayCavern.lean", "ReplayGranite.lean", "tools/npc_reach.py",
        "tools/ilview.py", "bat-statics.txt", "granite-statics.txt", "textures-bat.json", "textures-granite.json",
        "INTERFACE.md", "REPORT.md", "negative-attempts.ndjson")] + list(natural_args)
    tracked += sorted(HERE.glob("*.log")) + list(corpora.values()) + [c.parent / "input-integrity.json" for c in corpora.values()]
    tracked += [REPO / k for k in ils] + sorted((HERE / "controls").glob("*/results.json"))
    tracked += [HERE / d / f for d in ("build-release2-bat", "build-release2-granite") for f in ("receipt.json", "link.rsp")]
    tracked += sorted(HERE.glob("reach-granite-*.txt"))
    tracked = [t for t in dict.fromkeys(tracked) if Path(t).exists()]
    (HERE / "source-sha256.json").write_text(json.dumps({rel(q): sha(q) for q in tracked}, indent=2) + "\n")
    receipts = {k: json.loads((HERE / f"build-release2-{k}/receipt.json").read_text()) for k in exes}
    release = {
        "status": "RELEASE (stages 1-2: Cave Bat, Granite Elemental)",
        "scope": "Cave Bat (NPC 49): SetDefaults/birth, NPC.UpdateNPC (aiStyle 14 bat branch, noGravity update, UpdateCollision "
                 "falling through platforms, FindFrame, CheckActive) for a dry bat, HitEffect (dust, gore 82), NPCLoot. "
                 "Granite Elemental (NPC 483): SetDefaults/birth (classic stats), NPC.UpdateNPC (aiStyle 91 states 0/1/3/4, the "
                 "expert shell -1 with its Next(6), the not-entered state 2 transcribed, gravity only in the shell, FindFrame, "
                 "CheckActive), HitEffect (dust 240), NPCLoot (483 rules + coins + hearts), including Main A's night_zombie_contact "
                 "update-38 natural birth and its continuation. Generic StrikeNPC math stays OriginalStarterMelee's; expert "
                 "ScaleStats is the caller's. Black / mother slimes, skeletons, giant worm: later stages. Not the caller, actors "
                 "pool or whole game.",
        "sourceOriginalDesktopSha256": json.loads(next(iter(corpora.values())).read_text())["desktopSha256"],
        "formalSource": {rel(FORMAL): formal_sha},
        "frozenDependencies": {rel(f): sha(f) for f in frozen},
        "originalMethodIdentity": ils,
        "privateBuild": {k: {"receipt": rel(HERE / f"build-release2-{k}/receipt.json"),
                             "receiptSha256": sha(HERE / f"build-release2-{k}/receipt.json"),
                             "executableSha256": r["executable"]["sha256"], "responseFileSha256": r["responseFile"]["sha256"],
                             "closure": {m["module"]: {x: m[x] for x in ("sourceSha256", "oleanSha256", "cSha256", "objectSha256")}
                                         for m in r["modules"]}} for k, r in receipts.items()},
        "positive": results,
        "negatives": {**neg, "allAttempts": "negative-attempts.ndjson", "earlierSourceRuns": stale},
        "artifacts": {n: sha(HERE / n) for n in ("INTERFACE.md", "REPORT.md", "source-sha256.json")},
    }
    (HERE / "RELEASE.json").write_text(json.dumps(release, indent=2) + "\n")
    print(json.dumps({k: v["result"] for k, v in results.items()}, indent=1), neg, stale)


if __name__ == "__main__":
    main()
