"""Negative controls for OriginalTownNpcSpawn: each mutant is a one-site source change compiled into a private copy
(the shared sources are only read) and replayed against the same native captures; it must be detected.
usage: controls.py SURVEY_DIR CASES_DIR [CASES_DIR ...] [--only name,...]"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import hashlib, json, subprocess, sys
sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.dont_write_bytecode = True
import build_replay
ROOT = Path(__file__).resolve().parent; BASE = ROOT.parent.parent
MOD = "Lean4Terria.OriginalTownNpcSpawn"
TOWN = "Lean4Terria.OriginalWorldTimePhase.Town"
CASES = [
 # TrySpawningTownNPC
 ("try-period-inclusive", MOD, "if delay < ctx.npcSpawnPeriod then return none", "if delay ≤ ctx.npcSpawnPeriod then return none"),
 ("try-delay-not-reset", MOD, "  modify fun s => { s with st := { s.st with npcSpawnDelay := 0 } }\n", "  pure ()\n"),
 ("try-wall34-no-draw", MOD, "if t.wall == 34 then", "if false then"),
 ("try-wall34-veto-inverted", MOD, "if (← draw 0 4) != 0 then return none", "if (← draw 0 4) == 0 then return none"),
 ("try-invasion-ignored", MOD, "if ctx.invasionType > 0 || ctx.eclipse then return none", "if ctx.eclipse then return none"),
 ("try-eclipse-ignored", MOD, "if ctx.invasionType > 0 || ctx.eclipse then return none", "if ctx.invasionType > 0 then return none"),
 # SpawnTownNPC
 ("spawn-wallhouse-ignored", MOD, "      setRoom fun r => { r with canSpawn := true }\n", "      pure ()\n"),
 ("spawn-hiscore-zero-ok", MOD, "if (← get).st.room.hiScore ≤ 0 then return 0", "if (← get).st.room.hiScore < 0 then return 0"),
 ("spawn-no-roomneeds", MOD, "    if !(← room (OriginalHousing.roomNeeds w)) then return 0\n", "    let _ ← room (OriginalHousing.roomNeeds w)\n"),
 ("spawn-homeless-move-disabled", MOD, "    if loc1 != -1 then", "    if false then"),
 ("spawn-keep-homeless-without-anynpcs", MOD, "      if ← anyNPCs pri then\n        keepHomeless := true", "      keepHomeless := true"),
 ("spawn-moved-home-not-cleared", MOD, "homeless := false, homelessDespawn := false } }", "homeless := true, homelessDespawn := false } }"),
 ("spawn-lastfoundhouse-swapped", MOD, "lastFoundHouse := (x, y)", "lastFoundHouse := (y, x)"),
 ("spawn-no-anynpcs-veto", MOD, "    if ← anyNPCs (← get).st.prioritizedTownNPCType then canSpawnNew := false\n", ""),
 ("spawn-alternate-room-skipped", MOD, "if let some (px, py) := hasRoom ctx loc0 then", "if let some (px, py) := (none : Option (Int × Int)) then"),
 ("spawn-alternate-room-y-offset", MOD, "spawnTownNPCCore ctx fuel px (py - 2) true", "spawnTownNPCCore ctx fuel px (py - 1) true"),
 ("spawn-alternate-best-not-restored", MOD, "        setRoom fun r => { r with bestX := bx, bestY := by_ }\n", ""),
 ("spawn-occupied-check-dropped", MOD, "then return 3", "then pure ()"),
 ("spawn-visibility-ignored", MOD, "    let mut found := !playerSees ctx (screenRect ctx x y)", "    let mut found := true"),
 ("spawn-search-below-surface", MOD, "if !found && !(Float.ofInt y > w.worldSurface) then", "if !found then"),
 ("search-sides-swapped", MOD, "x := if side == 0 then bestX + k else bestX - k", "x := if side == 0 then bestX - k else bestX + k"),
 ("search-margin-eleven", MOD, "if x > 10 && x < w.maxTilesX - 10 then", "if x > 11 && x < w.maxTilesX - 10 then"),
 ("search-bottom-unclamped", MOD, "        if bottom > w.worldSurface then bottom := w.worldSurface\n", ""),
 ("search-standing-two-rows", MOD, "(x - 1) (x + 1) (y - 3) (y - 1)", "(x - 1) (x + 1) (y - 2) (y - 1)"),
 ("search-ignores-players", MOD, "                found := !playerSees ctx (screenRect ctx x y)", "                found := true"),
 ("search-first-solid-not-final", MOD, "              break\n          yy := yy + 1", "          yy := yy + 1"),
 ("screen-safe-range-y", MOD, "safeRangeY : Int := 39", "safeRangeY : Int := 30"),
 ("screen-width", MOD, "sWidth : Int := 1920", "sWidth : Int := 1600"),
 ("player-box-height", MOD, "  height : Int := 42", "  height : Int := 20"),
 # NewNPC
 ("newnpc-one-draw", MOD, "else if type == 637 || type == 638 || type == 656 then 3 else 2,", "else if type == 637 || type == 638 || type == 656 then 3 else 1,"),
 ("newnpc-old-man-draws", MOD, "{ draws := if type == 37 || type == 142 then 0", "{ draws := if type == 142 then 0"),
 ("newnpc-good-world-roll-missing", MOD, "  if ctx.getGoodWorld then\n    if (← draw 0 3) != 0 then", "  if false then\n    if (← draw 0 3) != 0 then"),
 ("newnpc-protected-slots-free", MOD, "sl.npc.active || sl.spawnSlotProtected > 0", "sl.npc.active"),
 ("newnpc-no-protect-mark", MOD, "lookForHomeTimeout := 0, spawnSlotProtected := 2,", "lookForHomeTimeout := 0, spawnSlotProtected := 0,"),
 ("newnpc-full-not-detected", MOD, "    if slot == maxNPCs then\n      if ctx.extraSlotType != loc0 then return 4", "    if false then\n      if ctx.extraSlotType != loc0 then return 4"),
 ("birth-direction-swapped", MOD, "if x < bestX then some 1 else if x > bestX then some (-1) else none", "if x < bestX then some (-1) else if x > bestX then some 1 else none"),
 ("birth-home-from-spot", MOD, "{ sl with npc := { sl.npc with homeTileX := bestX, homeTileY := bestY }, direction", "{ sl with npc := { sl.npc with homeTileX := x, homeTileY := bestY }, direction"),
 ("birth-canspawn-kept", MOD, "    setCanSpawnFlag \"SpawnTownNPC IL_04bd\" loc0 false\n", ""),
 ("birth-priority-kept", MOD, "    modify fun s => { s with st := { s.st with prioritizedTownNPCType := 0 } }\n    return 1", "    return 1"),
 ("unlock-merchant-missing", MOD, "  | 17 => { u with merchant := true }", "  | 17 => u"),
 ("unlock-nurse-missing", MOD, "  | 18 => { u with nurse := true }", "  | 18 => u"),
 ("unlock-arms-as-demolitionist", MOD, "  | 19 => { u with armsDealer := true }", "  | 19 => { u with demolitionist := true }"),
 # helpers
 ("prioritized-hasroomquick-ignored", MOD, "    if hasRoomQuick ctx i then return i", "    if false then return i"),
 ("prioritized-no-canspawn-clear", MOD, "      setCanSpawnFlag \"IsThereASpawnablePrioritizedTownNPC IL_0072\" i false\n", ""),
 ("prioritized-first-candidate", MOD, "if i == (← get).st.prioritizedTownNPCType then result := i", "if result == -1 then result := i"),
 ("homeless-lookup-ignores-timeout", MOD, "n.type == type && sl.lookForHomeTimeout == 0 then", "n.type == type then"),
 ("update-priority-ignores-timeout", MOD, "sl.lookForHomeTimeout == 0 && n.type != 368", "n.type != 368"),
 ("update-priority-takes-truffle", MOD, "n.type != 368 && n.type != 160 then", "n.type != 368 then"),
 ("houses-round-robin-off", MOD, "let mut num : Int := (frame.gameUpdateCount % count.toNat : Nat)", "let mut num : Int := 0"),
 ("houses-view-size", MOD, "(frame.maxWorldViewSize.1.tdiv 32, frame.maxWorldViewSize.2.tdiv 32)", "(frame.maxWorldViewSize.1.tdiv 30, frame.maxWorldViewSize.2.tdiv 32)"),
 ("houses-can-spawn-new", MOD, "spawnTownNPC { ctx with world := force379 w } px py false", "spawnTownNPC { ctx with world := force379 w } px py true"),
 ("houses-center-integer", MOD, "let cx := p.x + Float32.ofInt p.width / 2", "let cx := p.x + Float32.ofInt (p.width / 2 + 1)"),
 # census driver
 ("census-quickfindhome-dropped", MOD, "      setSlot slot fun sl => { sl with npc := res.npc }\n", ""),
 ("census-room-state-dropped", MOD, "      modify fun s => { s with st := { s.st with room := res.state } }\n", ""),
 ("census-old-man-start-one", MOD, "let slot ← newNPC ctx 37 0", "let slot ← newNPC ctx 37 1"),
 ("census-old-man-home-missing", MOD, "{ sl with npc := { sl.npc with homeless := false, homeTileX := inputs.dungeonX, homeTileY := inputs.dungeonY } }", "{ sl with npc := { sl.npc with homeless := false } }"),
 ("census-bestiary-half", MOD, "(.bestiary inputs.bestiaryCompletion)", "(.bestiary 0.5)"),
 ("room-statics-not-threaded", MOD, "  | .ok (a, r) => set { s with st := { s.st with room := r } }; pure a", "  | .ok (a, _) => pure a"),
 # census conditions in OriginalWorldTimePhase/Town.lean (A's file, mutated only in a private copy): the boundaries the
 # replay must see for the merchant (50 silver) and the nurse (statLifeMax 120)
 ("town-merchant-49-silver", TOWN, "if coins ≥ 5000 then return true", "if coins ≥ 4999 then return true"),
 ("town-merchant-51-silver", TOWN, "if coins ≥ 5000 then return true", "if coins ≥ 5001 then return true"),
 ("town-merchant-silver-value", TOWN, "else if item.typeId == 72 then 100", "else if item.typeId == 72 then 99"),
 ("town-nurse-119", TOWN, "p.lifeMax.tdiv 20 > 5", "p.lifeMax.tdiv 20 ≥ 5"),
 ("town-nurse-needs-no-merchant", TOWN, "(18,c.nurse && missing 18 && count c 17 > 0)", "(18,c.nurse && missing 18)"),
 ("town-census-threshold", TOWN, "if check < (7200 : Int).tdiv context.worldUpdateRate then", "if check ≤ (7200 : Int).tdiv context.worldUpdateRate then"),
 ("town-party-roll-missing", TOWN, "  let (roll,rng) := state.world.random.next 0 40\n  let state := {state with world.random:=rng}", "  let (roll,_rng) := state.world.random.next 0 40\n  let state := state"),
]


def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def run(survey, pairs, name, mod, old, new):
    d = ROOT / "controls" / name; d.mkdir(parents=True, exist_ok=True)
    rel = mod.replace(".", "/") + ".lean"
    src = (BASE / rel).read_text()
    if src.count(old) != 1:
        return dict(name=name, module=mod, error=f"pattern count {src.count(old)}", built=False, detected=False)
    m = d / "src" / rel; m.parent.mkdir(parents=True, exist_ok=True); m.write_text(src.replace(old, new))
    ok, what = build_replay.build(d / "replay", ROOT / "TownReplay.lean", {mod: m}, share=ROOT / "build-replay")
    rec = dict(name=name, module=mod, old=old, new=new, sourceSha256=sha(m), built=ok)
    if not ok:
        rec.update(stage=what, detected=False); return rec
    r = subprocess.run([what, survey, *pairs], capture_output=True, text=True, timeout=3600); text = r.stdout + r.stderr
    (d / "replay.log").write_text(text)
    first = next((l for l in text.splitlines() if l.startswith("FIRST DIFFERENCE")), "")
    rec.update(binarySha256=sha(what), exit=r.returncode, first=first[:400], detected=r.returncode == 1 and bool(first))
    return rec


if __name__ == "__main__":
    args = sys.argv[1:]
    only = None
    if "--only" in args:
        k = args.index("--only"); only = set(args[k + 1].split(",")); args = args[:k] + args[k + 2:]
    survey = str(ROOT / args[0] / "native.json")
    pairs = []
    for d in args[1:]:
        scen = next((ROOT / d).glob("*scenarios.json"))
        pairs += [str(scen), str(ROOT / d / "native.json")]
    todo = [c for c in CASES if not only or c[0] in only]
    with ThreadPoolExecutor(4) as ex:
        out = list(ex.map(lambda c: run(survey, pairs, *c), todo))
    for r in out:
        print(r["name"], "BUILT" if r["built"] else "BUILD-FAILED", "DETECTED" if r["detected"] else "not detected", "|", (r.get("first") or r.get("stage") or r.get("error") or "")[:150], flush=True)
    if not only:
        (ROOT / "controls" / "results.json").write_text(json.dumps(dict(survey=survey, pairs=pairs, results=out), indent=1) + "\n")
        print(sum(r["detected"] for r in out), "/", len(out), "detected;", sum(not r["built"] for r in out), "build failures")
