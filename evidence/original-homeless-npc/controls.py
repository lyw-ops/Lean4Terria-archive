"""Negative controls for OriginalHomelessNpc. usage: controls.py [name ...]"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import hashlib, json, os, subprocess, sys
sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.dont_write_bytecode = True
import build_replay
ROOT = Path(__file__).resolve().parent; BASE = ROOT.parent.parent
M = "Lean4Terria.OriginalHomelessNpc"
def pick(f): return next(d for d in sorted(os.listdir(ROOT)) if d.startswith("h") and (ROOT / d / f).exists())
C5 = pick("hspawn5-scenarios.json")
A, B, U, C3, C4 = pick("hspawn-scenarios.json"), pick("hspawn2-scenarios.json"), pick("hunspawn-scenarios.json"), pick("hspawn3-scenarios.json"), pick("hspawn4-scenarios.json")
CASES = [
 ("unspawn-ignores-sight", "if playerSees players (screenRect tx ty) then return {}\n  return { removed := some index }", "return { removed := some index }"),
 ("unspawn-clear-needs-all-three", "if !(n.homeless && n.active && n.townNPC) then return { cleared := some index }", "if !(n.homeless || n.active || n.townNPC) then return { cleared := some index }"),
 ("unspawn-never-clears", "if !(n.homeless && n.active && n.townNPC) then return { cleared := some index }", "if false then return { cleared := some index }"),
 ("unspawn-ignores-townnpc", "if !(n.homeless && n.active && n.townNPC) then return { cleared := some index }", "if !(n.homeless && n.active) then return { cleared := some index }"),
 ("unspawn-center-off", "let tx := (n.cx / 16).toInt32.toInt\n  let ty := (n.cy / 16).toInt32.toInt\n  if playerSees", "let tx := (n.cx / 16).toInt32.toInt + 1\n  let ty := (n.cy / 16).toInt32.toInt\n  if playerSees"),
 ("screen-safe-range-y", "private def safeRangeY : Int := 39", "private def safeRangeY : Int := 38"),
 ("screen-width", "private def sWidth : Int := 1920", "private def sWidth : Int := 1918"),
 ("spawn-night-allowed", "if w.eclipse || !w.dayTime then return unchanged", "if w.eclipse then return unchanged"),
 ("spawn-invasion-ignored", "if w.invasionType > 0 && w.invasionDelay == 0 && w.invasionSize > 0 then return unchanged", "if false then return unchanged"),
 ("spawn-no-priority-check", "if w.prioritizedTownNPCType == 0 then return unchanged", "if false then return unchanged"),
 ("spawn-timeout-ignored", "if w.homelessSpawnTimeout > 0 then return unchanged", "if false then return unchanged"),
 ("spawn-needs-no-homed", "if !(npcs.any isHomedTown) then return unchanged", "if false then return unchanged"),
 ("homed-includes-old-man", "n.active && n.townNPC && !n.homeless && n.type != 37 && n.type != 453 && n.type != 368", "n.active && n.townNPC && !n.homeless && n.type != 453 && n.type != 368"),
 ("homed-includes-merchant368", "n.active && n.townNPC && !n.homeless && n.type != 37 && n.type != 453 && n.type != 368", "n.active && n.townNPC && !n.homeless && n.type != 37 && n.type != 453"),
 ("any-homeless-skip-guide", "n.homeless && n.type != 37 && n.type != 453 && n.type != 368 && n.type != 160", "n.homeless && n.type != 37 && n.type != 453 && n.type != 368 && n.type != 160 && n.type != 22"),
 ("any-homeless-counts-truffle", "n.type != 368 && n.type != 160", "n.type != 368"),
 ("any-homeless-ignored", "if anyHomeless npcs then return unchanged", "if false then return unchanged"),
 ("prioritized-present-ignored", "if npcs.any fun n => n.active && n.type == w.prioritizedTownNPCType then return unchanged", "if false then return unchanged"),
 ("prioritized-inactive-counts", "if npcs.any fun n => n.active && n.type == w.prioritizedTownNPCType then return unchanged", "if npcs.any fun n => n.type == w.prioritizedTownNPCType then return unchanged"),
 ("candidate-old-man", "if n.active && n.townNPC && n.type != 37 && !n.homeless then cands := cands.push (n.homeX, n.homeY)", "if n.active && n.townNPC && !n.homeless then cands := cands.push (n.homeX, n.homeY)"),
 ("no-pick-draw", "let (pick, r) := rng.next 0 cands.size", "let (pick, r) := ((0 : Int), rng)"),
 ("scan-no-platform-ground", "(solidTile tiles x bestY || (match tiles.get? x bestY with | some t => TileTables.solidTopTypes.contains t.type | none => false)) &&", "solidTile tiles x bestY &&"),
 ("scan-two-rows-above", "[1, 2, 3].all fun k => match tiles.get? x (bestY - k) with", "[1, 2].all fun k => match tiles.get? x (bestY - k) with"),
 ("scan-left-nine", "while x > hx - 10 do", "while x > hx - 9 do"),
 ("scan-right-nine", "while x < hx + 10 do", "while x < hx + 9 do"),
 ("attempt-threshold-19", "    if attempt < 20 then", "    if attempt < 19 then"),
 ("attempt-margin-zero", "if n < bestX - 1 || n > bestX + 1 then", "if n < bestX || n > bestX then"),
 ("attempts-29", "for attempt in [:30] do", "for attempt in [:29] do"),
 ("search-ring-from-21", "for ring in [20:500] do", "for ring in [21:500] do"),
 ("search-sides-swapped", "spawnX := if side == 0 then bestX + (ring : Int) * 2 else bestX - (ring : Int) * 2", "spawnX := if side == 0 then bestX - (ring : Int) * 2 else bestX + (ring : Int) * 2"),
 ("search-top-clamp", "if top < 10 then top := 10", "if top < 9 then top := 9"),
 ("search-bottom-clamp-missing", "if bottom > w.worldSurface then bottom := w.worldSurface", "pure ()"),
 ("search-liquid-two-rows", "let liquidAbove := [3, 2, 1].any fun k", "let liquidAbove := [3, 2].any fun k"),
 ("search-solid-rect-two-rows", "(spawnX - 1) (spawnX + 1) (y - 3) (y - 1)", "(spawnX - 1) (spawnX + 1) (y - 2) (y - 1)"),
 ("search-ignores-players", "found := !playerSees players (screenRect spawnX y)", "found := true"),
 ("search-bounds-eleven", "if spawnX > 10 && spawnX < w.maxTilesX - 10 then", "if spawnX > 11 && spawnX < w.maxTilesX - 10 then"),
 ("newnpc-worthy-draw-missing", "(newNpcDraws w.prioritizedTownNPCType + (if w.getGoodWorld then 1 else 0))", "(newNpcDraws w.prioritizedTownNPCType)"),
 ("newnpc-one-draw", "(newNpcDraws w.prioritizedTownNPCType + (if w.getGoodWorld then 1 else 0))", "((newNpcDraws w.prioritizedTownNPCType - 1) + (if w.getGoodWorld then 1 else 0))"),
 ("newnpc-pet-draws-two", "if type == 637 || type == 638 || type == 656 then 3 else 2", "2"),
 ("announcement-draw-missing", "let (variant, rng) := p.rng.next 0 6\n  { rng, timeout", "let variant : Int := 0\n  let rng := p.rng\n  { rng, timeout"),
 ("announcement-range", "let (variant, rng) := p.rng.next 0 6", "let (variant, rng) := p.rng.next 0 5"),
 ("birth-direction-swapped", "if spawnX < bestX then 1 else if spawnX > bestX then -1 else 0", "if spawnX < bestX then -1 else if spawnX > bestX then 1 else 0"),
 ("birth-type-merchant", "type := w.prioritizedTownNPCType, x := spawnX * 16", "type := 17, x := spawnX * 16"),
 ("boundary-town-spawn-timeout", "| .spawned after => return .done { rng := after, timeout := 54000 }", "| .spawned after => return .done { rng := after, timeout := 5400 }"),
 ("boundary-spawned-keeps-before-stream", "| .spawned after => return .done { rng := after, timeout := 54000 }", "| .spawned _ => return .done { rng, timeout := 54000 }"),
 ("boundary-spawned-ignores-timeout", "| .spawned after => return .done { rng := after, timeout := 54000 }", "| .spawned after => return .done { rng := after, timeout := w.homelessSpawnTimeout }"),
 ("boundary-spawned-continues", "| .spawned after => return .done { rng := after, timeout := 54000 }", "| .spawned after => rng := after"),
 ("gates-open-night", "!(w.eclipse || !w.dayTime) &&", "!(w.eclipse) &&"),
 ("gates-open-timeout", "!(w.homelessSpawnTimeout > 0) &&", "true &&"),
 ("gates-open-priority", "w.prioritizedTownNPCType != 0 && !(w.homelessSpawnTimeout > 0)", "!(w.homelessSpawnTimeout > 0)"),
 ("gates-open-any-homeless", "npcs.any isHomedTown && !(anyHomeless npcs) &&", "npcs.any isHomedTown &&"),
 ("gates-open-present", "!(npcs.any fun n => n.active && n.type == w.prioritizedTownNPCType)\n", "true\n"),
 ("housed-quickfind-homeless-kept", "homeless := r.npc.homeless,", "homeless := true,"),
 ("housed-quickfind-despawn-kept", "homelessDespawn := r.npc.homelessDespawn, progressionEvent", "homelessDespawn := true, progressionEvent"),
 ("housed-quickfind-home-x-kept", "let q : Quick := { homeTileX := r.npc.homeTileX,", "let q : Quick := { homeTileX := p.homeTileX,"),
 ("housed-quickfind-home-y-kept", "homeTileY := r.npc.homeTileY, homeless", "homeTileY := p.homeTileY, homeless"),
 ("housed-room-state-dropped", ".ok (spawnHomelessNPCFinish p q (some slot), r.state)", ".ok (spawnHomelessNPCFinish p q (some slot), room)"),
 ("housed-bestxy-not-staged", "{ room with bestX := p.homeTileX, bestY := p.homeTileY }", "room"),
 ("housed-slot-from-zero", "let slot ← slotFor p.type", "let slot ← slotFor p.type\n    let slot := if slot == 0 then 0 else slot - 1"),
 ("housed-new-npc-category-zero", "homeTileX := p.homeTileX, homeTileY := p.homeTileY, housingCategory := (OriginalHousingTables.housingCategory p.type).getD 0 }", "homeTileX := p.homeTileX, homeTileY := p.homeTileY, housingCategory := 0 }"),
 ("housed-donor-category-zero", "homeTileX := n.homeX, homeTileY := n.homeY, housingCategory := (OriginalHousingTables.housingCategory n.type).getD 0 }", "homeTileX := n.homeX, homeTileY := n.homeY, housingCategory := 0 }"),
 ("housed-donors-townnpc-false", "{ active := n.active, type := n.type, townNPC := n.townNPC, homeless := n.homeless,", "{ active := n.active, type := n.type, townNPC := false, homeless := n.homeless,"),
 ("housed-donors-homeless-false", "homeless := n.homeless, homelessDespawn := n.homelessDespawn,\n        homeTileX := n.homeX", "homeless := false, homelessDespawn := n.homelessDespawn,\n        homeTileX := n.homeX"),
 ("housed-new-npc-not-homeless", "{ active := true, type := p.type, townNPC := true, homeless := true, homelessDespawn := true,", "{ active := true, type := p.type, townNPC := true, homeless := false, homelessDespawn := true,"),
 ("housed-event-ignored", "progressionEvent := r.events.any fun e => e == .notifyProgressionEvent 8 }", "progressionEvent := false }"),
 ("birth-slot-zero", "slot, type := p.type, x := p.x", "slot := some 0, type := p.type, x := p.x"),
]
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def one(name, old, new):
    d = ROOT / "controls" / name; d.mkdir(parents=True, exist_ok=True)
    done = d / "result.json"
    cur = (BASE / (M.replace(".", "/") + ".lean")).read_text()
    if done.exists():
        r = json.loads(done.read_text())
        if r.get("baseSha256") == hashlib.sha256(cur.encode()).hexdigest(): return r
    r = _one(name, old, new, d); r["baseSha256"] = hashlib.sha256(cur.encode()).hexdigest()
    if r.get("allBuilt") is not None and "error" not in r: done.write_text(json.dumps(r))
    return r
def _one(name, old, new, d):
    src = (BASE / (M.replace(".", "/") + ".lean")).read_text()
    if src.count(old) != 1:
        return dict(name=name, error=f"pattern count {src.count(old)}", allBuilt=False, detected=False)
    m = d / "src" / (M.replace(".", "/") + ".lean"); m.parent.mkdir(parents=True, exist_ok=True); m.write_text(src.replace(old, new))
    ok, what = build_replay.build(d / "replay", ROOT / "HomelessReplay.lean", {M: m}, share=ROOT / "build-replay-h2")
    rec = dict(name=name, old=old, new=new, sourceSha256=sha(m), allBuilt=ok)
    if not ok:
        rec.update(stage=what, detected=False); return rec
    args = [what, str(ROOT / "town-survey.json")] + [str(ROOT / x) for x in (f"{A}/hspawn-scenarios.json", f"{A}/native.json", f"{B}/hspawn2-scenarios.json", f"{B}/native.json", f"{U}/hunspawn-scenarios.json", f"{U}/native.json", f"{C3}/hspawn3-scenarios.json", f"{C3}/native.json", f"{C4}/hspawn4-scenarios.json", f"{C4}/native.json", f"{C5}/hspawn5-scenarios.json", f"{C5}/native.json")]
    r = subprocess.run(args, capture_output=True, text=True, timeout=3000); text = r.stdout + r.stderr
    (d / "replay.log").write_text(text)
    first = next((l for l in text.splitlines() if l.startswith("FIRST DIFFERENCE")), "")
    rec.update(binarySha256=sha(what), exit=r.returncode, first=first[:300], detected=r.returncode != 0)
    return rec
if __name__ == "__main__":
    wanted = set(sys.argv[1:]); todo = [c for c in CASES if not wanted or c[0] in wanted]
    with ThreadPoolExecutor(4) as ex:
        out = list(ex.map(lambda c: one(*c), todo))
    for r in out:
        print(r["name"], "BUILT" if r["allBuilt"] else "BUILD-FAILED", "DETECTED" if r["detected"] else "not detected", "|", r.get("first", r.get("stage", r.get("error", "")))[:130], flush=True)
    if not wanted:
        (ROOT / "controls" / "results.json").write_text(json.dumps(out, indent=1) + "\n")
        print(sum(r["detected"] for r in out), "/", len(out), "detected;", sum(not r["allBuilt"] for r in out), "build failures")
