"""Collect the release evidence of OriginalTownNpcSpawn into RELEASE.json and SHA256SUMS (read-only over the evidence)."""
import hashlib, json, re
from pathlib import Path
ROOT = Path(__file__).resolve().parent; BASE = ROOT.parent.parent


def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()


captures = [("survey", "survey-x5t84m3l", None), ("hand", "cases-g0s_bhz9", "hand-scenarios.json"),
            ("extra", "cases-2qmhd2bd", "extra-scenarios.json"), ("random", "cases-4ycajcpg", "scenarios.json"),
            ("targeted", "cases-wwfg0ikm", "extra2-scenarios.json")]
cap = {}
for name, d, scen in captures:
    n = json.loads((ROOT / d / "native.json").read_text())
    integ = json.loads((ROOT / d / "input-integrity.json").read_text())
    rec = dict(dir=d, nativeSha256=sha(ROOT / d / "native.json"), desktopSha256=n["desktopSha256"],
               installUnchanged=integ["before"] == integ["after"], probeSha256=sha(ROOT / d / "TownProbe.cs"))
    if scen:
        rec.update(scenarios=scen, scenariosSha256=sha(ROOT / d / scen), cases=len(n["rows"]),
                   steps=sum(len(r["steps"]) for r in n["rows"]), nativeFailures=sum(1 for r in n["rows"] if r["fail"] or any(s["fail"] for s in r["steps"])))
    cap[name] = rec
log = (ROOT / "replay.log").read_text()
m = re.search(r"(\d+) comparisons, all equal; births (\d+); SpawnTownNPC results seen \[([^\]]*)\]", log)
controls = json.loads((ROOT / "controls" / "results.json").read_text())["results"]
src = BASE / "Lean4Terria/OriginalTownNpcSpawn.lean"
receipt = json.loads((ROOT / "build-replay" / "build-receipt.json").read_text())
built = {r["module"]: r["sha256"] for r in receipt["modules"]}
assert built["Lean4Terria.OriginalTownNpcSpawn"] == sha(src), "replay binary was built from a different source"
undetected = [c["name"] for c in controls if not c["detected"]]
release = dict(
    module="Lean4Terria.OriginalTownNpcSpawn", source=str(src.relative_to(BASE)), sourceSha256=sha(src),
    imports={k: v for k, v in built.items() if k in ("Lean4Terria.OriginalHousing", "Lean4Terria.OriginalHousingTables",
             "Lean4Terria.OriginalWorldTimePhase", "Lean4Terria.OriginalWorldTimePhase.Town", "Lean4Terria.UnifiedRandom",
             "Lean4Terria.OriginalBestiaryProgress")},
    original=dict(file="Terraria.app/Contents/Resources/Terraria.exe (desktop 1.4.5.8, read only)", sha256=cap["survey"]["desktopSha256"]),
    il={p.name: sha(p) for p in sorted((ROOT / "il").glob("*.il"))},
    captures=cap,
    replay=dict(binarySha256=receipt["replay"]["binarySha256"], replaySourceSha256=receipt["replay"]["sha256"],
                comparisons=int(m.group(1)), births=int(m.group(2)), resultsSeen=m.group(3), allEqual=True),
    controls=dict(total=len(controls), detected=sum(c["detected"] for c in controls), undetected=undetected,
                  buildFailures=[c["name"] for c in controls if not c["built"]]),
)
# births by type and homeless -> housed transitions, from the native captures
births, moves = {}, 0
for _, d, scen in captures[1:]:
    for r in json.loads((ROOT / d / "native.json").read_text())["rows"]:
        for a, b in zip(r["steps"], r["steps"][1:]):
            pa = {x[0]: x for x in a["s"]["npcs"]}
            for x in b["s"]["npcs"]:
                if x[0] not in pa or pa[x[0]][1] != x[1]: births[x[1]] = births.get(x[1], 0) + 1
                elif pa[x[0]][3] and not x[3]: moves += 1
release["coverage"] = dict(birthsByType={str(k): v for k, v in sorted(births.items())}, homelessHoused=moves)
release["closingCriteria"] = {
    "conditionsNotMet": ["merchant-49s99c", "coins-4999-copper", "coins-slot58-ignored", "coins-zero-stack", "nurse-life-119", "nurse-life-119-b", "nurse-no-merchant", "demolitionist-no-merchant", "room-missing-chair", "no-house-wall", "invasion", "eclipse", "census-cadence", "cadence", "wall34"],
    "firstArrival": ["merchant-arrives", "merchant-gold", "merchant-two-players-sum", "coins-5000-copper", "coins-mixed", "coins-overflow", "nurse-arrives", "nurse-life-120-b", "nurse-second-player", "arms-dealer", "arms-dealer-gun", "demolitionist", "dye-trader", "dye-trader-dye", "dye-trader-misc", "dryad", "old-man", "guide-missing"],
    "severalRooms": ["merchant-then-nurse", "alternate-room", "alternate-room-bad", "alternate-room-occupied", "alternate-room-visible", "prioritized-hasroom-lower-id", "prioritized-occupant-of-room", "houses-round-robin", "random-* (1-4 houses each)"],
    "noDuplicate": ["merchant-exists", "prioritized-anynpcs-clears", "veto-truffle-alive-pet", "veto-truffle-alive-merchant", "merchant-gold (second census)", "pet-cat (second census)"],
    "fullMerchantNurseProcess": ["merchant-arrives", "nurse-arrives", "nurse-arrives-400", "merchant-then-nurse", "homeless-merchant-moves-in", "homeless-via-houses"],
    "compared": "after every operation: Main.rand (all 56 table entries + cursor, FNV hash), checkForSpawns, npcSpawnDelay, prioritizedTownNPCType, every townNPCCanSpawn flag, 20 WorldGen room statics, nine unlocked flags, LastFoundHouse, the alternate-room flag, tileSolid[379], the bestiary completion bits, and every active or protected Main.npc slot (type, active, homeless, home tile, direction, netUpdate, homelessDespawn, Bottom-centre bits, spawnSlotProtected, townNPC); SpawnTownNPC's result where the caller sees it",
}
release["equivalentMutants"] = {
    "spawn-occupied-check-dropped": "SpawnTownNPC IL_01ab IsRoomConsideredAlreadyOccupied(bestX, bestY, prioritized) can only be true for an incompatible active homed NPC whose home is exactly (bestX, bestY); ScoreRoom (IL_0080, same type) already sets hiScore = -1 for any such NPC because the chosen spot and the tile above it are inside the room (ScoreRoom IL_030c..03a4), and between the two calls only the alternate-room recursion can re-home an NPC, onto a different room's spot. No capture returns 3; the transcription keeps the check."}
(ROOT / "RELEASE.json").write_text(json.dumps(release, indent=1) + "\n")
files = [src, ROOT / "TownProbe.cs", ROOT / "TownReplay.lean", ROOT / "capture.py", ROOT / "safeio.py", ROOT / "build_replay.py",
         ROOT / "gen.py", ROOT / "gen_extra.py", ROOT / "gen_extra2.py", ROOT / "show.py", ROOT / "controls.py", ROOT / "release.py", ROOT / "replay.log", ROOT / "controls.log",
         ROOT / "controls" / "results.json", ROOT / "INTERFACE.md", ROOT / "RELEASE.json"]
for _, d, scen in captures:
    files += [ROOT / d / "native.json", ROOT / d / "input-integrity.json"] + ([ROOT / d / scen] if scen else [])
(ROOT / "SHA256SUMS").write_text("".join(f"{sha(f)}  {f.relative_to(BASE)}\n" for f in files))
print(json.dumps(release["replay"]), json.dumps(release["controls"]))
