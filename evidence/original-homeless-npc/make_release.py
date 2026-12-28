"""Writes RELEASE.json, source-sha256.json from the recorded evidence (refuses when anything does not line up).
usage: make_release.py REPLAY_LOG"""
import hashlib, json, re, sys, datetime
from pathlib import Path
ROOT = Path(__file__).resolve().parent; BASE = ROOT.parent.parent
EXPECT = "d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0"
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
log = Path(sys.argv[1]).read_text()
cm = dict(l.split("=") for l in (ROOT / "capture-map.txt").read_text().split())
scen = dict(SPAWN="hspawn-scenarios.json", SPAWN2="hspawn2-scenarios.json", SPAWN3="hspawn3-scenarios.json", SPAWN4="hspawn4-scenarios.json", SPAWN5="hspawn5-scenarios.json", UNSPAWN="hunspawn-scenarios.json")
caps, counts = {}, {}
for k, d in cm.items():
    d = Path(d); n = len(json.loads((ROOT / d / "native.json").read_text())["rows"])
    sc = json.loads((ROOT / d / scen[k]).read_text())["cases"]; assert len(sc) == n, (k, len(sc), n)
    counts[k] = n
    integ = json.loads((ROOT / d / "input-integrity.json").read_text())
    assert integ["before"] == integ["after"], d
    assert EXPECT in integ["before"].values(), d
    for f in ("input-integrity.json", "HomelessProbe.cs", "HomelessProbe.dll", "HomelessProbe.runtimeconfig.json", "native.json", scen[k]):
        caps[f"{d}/{f}"] = sha(ROOT / d / f)
    assert sha(ROOT / d / "HomelessProbe.cs") == sha(ROOT / "HomelessProbe.cs"), f"{d} was captured with another probe"
comp = {m.group(1): int(m.group(2)) for m in re.finditer(r"^(spawn\d?|unspawn): (\d+) comparisons, all equal$", log, re.M)}
assert set(comp) == {"spawn", "spawn2", "spawn3", "spawn4", "spawn5", "unspawn"}, comp
assert "FIRST DIFFERENCE" not in log
births = {m.group(1): m.groups()[1:] for m in re.finditer(r"^  (spawn\d?): births (\d+) \(QuickFindHome gave a home: (\d+)\), SpawnTownNPC arrivals (\d+), both refuse (\d+)$", log, re.M)}
rec = json.loads((ROOT / "build-replay-h2" / "build-receipt.json").read_text())
mods = {m["module"]: dict(source=str(Path(m["source"]).relative_to(BASE)), sha256=m["sha256"]) for m in rec["modules"]}
main = "Lean4Terria.OriginalHomelessNpc"
formal = sha(BASE / "Lean4Terria/OriginalHomelessNpc.lean")
assert mods[main]["sha256"] == formal if main in mods else True
res = json.loads((ROOT / "controls/results.json").read_text())
det = [r["name"] for r in res if r.get("detected")]; surv = [r for r in res if r.get("allBuilt") and not r.get("detected")]; bf = [r["name"] for r in res if not r.get("allBuilt")]
EQUIV = {
 "announcement-range": "Next(6) vs Next(5) consumes the same single sample; the variant only picks the chat line, which no native observable carries (IL_07eb..07f1: Main.rand.Next(6))",
 "housed-new-npc-category-zero": "UNCOVERED, not equivalent: the new NPC's own housing category (1 for a pet) is read only by IsRoomConsideredOccupiedForNPCIndex when another NPC's home equals the best spot; no capture reached that (46 spawn5 cases built for it: 18 homed elsewhere, 28 refused earlier by ScoreRoom). Pet newcomers are otherwise covered (sample-category path)",
 "housed-new-npc-not-homeless": "QuickFindHome writes `homeless` of the new NPC on every path (IL_01f1 / IL_0211 / IL_0227), so its input value is never read",
 "housed-event-ignored": "AchievementsHelper.NotifyProgressionEvent(8) has no observable in the capture; `progressionEvent` follows OriginalHousing.quickFindHome (homed iff event 8) and is not covered natively here",
}
assert all(r["name"] in EQUIV for r in surv), [r["name"] for r in surv]
assert not bf, bf
tools = {p: sha(ROOT / p) for p in ("HomelessProbe.cs", "HomelessReplay.lean", "gen_h.py", "gen_h3.py", "gen_h4.py", "gen_h5.py", "controls.py", "capture.py", "build_replay.py", "run-replay.sh", "make_release.py", "town-survey.json", "capture-map.txt") }
tools.update({p.name: sha(p) for p in sorted(ROOT.glob("il-*.txt"))})
(ROOT / "source-sha256.json").write_text(json.dumps(dict(
    sources={"Lean4Terria/OriginalHomelessNpc.lean": formal},
    dependsOn={v["source"]: v["sha256"] for k, v in mods.items() if k != main},
    captureDirectories=cm, captures=caps, tools=tools, replayLog=dict(file=Path(sys.argv[1]).name, sha256=sha(sys.argv[1])),
    replayBinary=sha(ROOT / "build-replay-h2/homelessreplay")), indent=1) + "\n")
fams = {"spawn": "spawnHomelessNPC (tile families, forced first hit)", "spawn2": "spawnHomelessNPC (terrain families)", "spawn3": "spawnHomelessNPC (guards)",
        "spawn4": "spawnHomelessNPCHoused: valid/occupied/shared/broken rooms, SpawnTownNPC arrivals, gated worlds, pet newcomers", "spawn5": "spawnHomelessNPCHoused: pet newcomers with an Old Man standing on the home tile (category compare in IsRoomConsideredOccupiedForNPCIndex)", "unspawn": "unspawnHomelessNPC"}
(ROOT / "RELEASE.json").write_text(json.dumps(dict(
    module="OriginalHomelessNpc", status="RELEASED", date=datetime.date.today().isoformat(),
    native="Terraria 1.4.5.8 desktop, unmodified physical private copy (APFS clone); hashes before/after in each input-integrity.json",
    replay=Path(sys.argv[1]).name,
    comparisons={fams[k]: v for k, v in comp.items()},
    scenarios={k: counts[{"spawn": "SPAWN", "spawn2": "SPAWN2", "spawn3": "SPAWN3", "spawn4": "SPAWN4", "spawn5": "SPAWN5", "unspawn": "UNSPAWN"}[k]] for k in comp},
    outcomes={k: dict(births=int(v[0]), quickFindHomeGaveAHome=int(v[1]), spawnTownNpcArrivals=int(v[2]), bothRefuse=int(v[3])) for k, v in births.items()},
    negativeControls=dict(total=len(res), detected=len(det), survivorsWithReason=EQUIV, buildFailures=len(bf), survivorsUnexplained=0,
                          note="with the final sources; detections were obtained against the first five capture families, the 4 survivors were rerun against all six (spawn5 added last, a superset)"),
    sourceHashes={"Lean4Terria/OriginalHomelessNpc.lean": formal},
    typedBoundaries=[
        "WorldGen.SpawnTownNPC(LastFoundHouse, true): the caller runs it (OriginalTownNpcSpawn.spawnTownNPC) and passes .notSpawned (result 0, touched nothing, drew nothing) or .spawned rngAfter (result 1); both differentially verified (80 arrivals with a valid empty room: timeout 54000, stream, slot, position, home and flags equal; every other case is a result-0 refusal that touched nothing). Results 2-5 are outside the module (the replay refuses to proceed on them)",
        "WorldGen.QuickFindHome: spawnHomelessNPCHoused runs the read-only OriginalHousing.quickFindHome and returns the shared room statics; verified against vanilla including valid free rooms, occupied rooms, a town pet sharing, bystanders (homeless / homed Old Man, Travelling Merchant) and broken rooms. The plain spawnHomelessNPC keeps the home and is valid only for worlds with no valid room around the home tile",
        "NPC.NewNPC internals: two Main.rand draws (three for the town pets 637/638/656, +1 in a getGoodWorld world), slot from the caller (slotFor: GetAvailableNPCSlot start 1); announcement text and broadcast; the progression event raised by QuickFindHome is derived from OriginalHousing and not natively observed here"],
    limits=["prioritizedTownNPCType 160 (Truffle) crashes QuickFindHome in the headless host (CheckSpecialTownNPCSpawningConditions needs mushroom-biome scans) and is excluded from the declared worlds",
            "prioritized types 37 and 142 (no NewNPC draws in the town leaf's table) are not exercised",
            "the Travel TileMap view is capped at 12 rows below the ground (the spot search never reads deeper); the housing view carries the full ground depth",
            "a native NullReferenceException in the room check (a flood reaching a tile with no Tile object) is replayed as a Lean refusal (counted per family in outcomes.bothRefuse), not as a value",
            "depends on OriginalTravelMerchant, OriginalHousing, OriginalHousingTables, OriginalTownNpcSpawn (replay only) as they are in the working tree"],
    history="2026-11-20: first release with QuickFindHome assumed unchanged (supersedes: captures taken without WorldGen.lastMaxTilesY and ContentSamples in the host, so no room check could succeed). Root review found the hole; this version routes QuickFindHome through OriginalHousing, recaptures every family with a corrected host and adds the SpawnTownNPC arrival family.",
    controls="controls/results.json"), indent=1) + "\n")
print("released", formal[:12], comp, len(det), "of", len(res))
