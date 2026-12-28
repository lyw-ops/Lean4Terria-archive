"""Negative controls for OriginalTravelMerchant: one text edit of the formal source per case, rebuilt and run against the captures.
usage: controls.py [name ...]"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import hashlib, json, os, subprocess, sys
sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.dont_write_bytecode = True
import build_replay
ROOT = Path(__file__).resolve().parent; BASE = ROOT.parent.parent
M, TT = "Lean4Terria.OriginalTravelMerchant", "Lean4Terria.OriginalTravelMerchant.TileTables"
SH = "shop-ojn7hcd1"
SP = next(d for d in sorted(os.listdir(ROOT)) if d.startswith("spawn-") and (ROOT / d / "spawn-scenarios.json").exists())
S2 = next(d for d in sorted(os.listdir(ROOT)) if d.startswith("spawn-") and (ROOT / d / "spawn2-scenarios.json").exists())
CA = next(d for d in sorted(os.listdir(ROOT)) if d.startswith("canadd-") and (ROOT / d / "native.json").exists())
UN = next(d for d in sorted(os.listdir(ROOT)) if d.startswith("unspawn-") and (ROOT / d / "native.json").exists())
CASES = [
 ("shop-getgood-not-expert", M, "if ctx.expertMode || ctx.flags.getGoodWorld then", "if ctx.expertMode then"),
 ("shop-3637-pair-range", M, "let (r, rng) := rng.next 0 6", "let (r, rng) := rng.next 0 5"),
 ("shop-base-count-range", M, "let (base, r) := rng.next 4 7", "let (base, r) := rng.next 4 8"),
 ("shop-satchel-ignored", M, "if ctx.flags.peddlersSatchelWasUsed then num := num + 1", "if false then num := num + 1"),
 ("shop-tenth-getgood-inverted", M, "if !ctx.flags.getGoodWorld then num := num + 1", "if ctx.flags.getGoodWorld then num := num + 1"),
 ("shop-hardmode-slot-zero", M, "runProgram Tables.getItem ctx.flags luck rar 2 item rng", "runProgram Tables.getItem ctx.flags luck rar 0 item rng"),
 ("shop-main-loop-slot-two", M, "runProgram Tables.getItem ctx.flags luck rar 0 0 rng", "runProgram Tables.getItem ctx.flags luck rar 2 0 rng"),
 ("shop-canadd-3633-range", M, "if e ≥ 3633 && e - 3633 ≤ 9 then return false", "if e ≥ 3633 && e - 3633 ≤ 8 then return false"),
 ("shop-canadd-3621-range", M, "if (e - 3621).toNat ≤ 1 && e ≥ 3621 then return false", "if (e - 3621).toNat ≤ 0 && e ≥ 3621 then return false"),
 ("shop-luck-first-not-highest", M, "| some b => if !(b ≥ p.luck) then best := some p.luck", "| some _ => pure ()"),
 ("shop-negative-luck-ignored", M, "if luck < 0 then\n    let (v, r) := rng.sample", "if luck < -10 then\n    let (v, r) := rng.sample"),
 ("shop-painting-not-last", M, "let (v, r) := runProgram Tables.getPainting ctx.flags luck rar 0 painting rng", "let (v, r) := runProgram Tables.getPainting ctx.flags luck rar 0 0 rng"),
 ("unspawn-ignores-sight", M, "if playerSees players (screenRect tx ty) then return { removed := none }\n  return { removed := some index }", "return { removed := some index }"),
 ("unspawn-center-rounds", M, "let tx := (n.cx / 16).toInt32.toInt", "let tx := (n.cx / 16).toInt32.toInt + 1"),
 ("screen-safe-range-y", M, "private def safeRangeY : Int := 39", "private def safeRangeY : Int := 38"),
 ("screen-safe-range-x", M, "private def safeRangeX : Int := 62", "private def safeRangeX : Int := 63"),
 ("screen-width", M, "private def sWidth : Int := 1920", "private def sWidth : Int := 1918"),
 ("spawn-night-allowed", M, "if w.eclipse || !w.dayTime then return { rng }", "if w.eclipse then return { rng }"),
 ("spawn-eclipse-allowed", M, "if w.eclipse || !w.dayTime then return { rng }", "if !w.dayTime then return { rng }"),
 ("spawn-invasion-ignored", M, "if w.invasionType > 0 && w.invasionDelay == 0 && w.invasionSize > 0 then return { rng }", "if false then return { rng }"),
 ("spawn-existing-merchant-ignored", M, "if npcs.any fun n => n.active && n.type == 368 then return { rng }", "if false then return { rng }"),
 ("spawn-old-man-candidate", M, "if n.active && n.townNPC && n.type != 37 && !n.homeless then cands := cands.push (n.homeX, n.homeY)", "if n.active && n.townNPC && !n.homeless then cands := cands.push (n.homeX, n.homeY)"),
 ("spawn-homeless-need-no-room", M, "        match rooms.reverse.find? fun r => r.1 == n.type with\n        | some r => cands := cands.push (r.2.1, r.2.2)\n        | none => pure ()", "        match rooms.reverse.find? fun r => r.1 == n.type with\n        | some r => cands := cands.push (r.2.1, r.2.2)\n        | none => cands := cands.push (n.homeX, n.homeY)"),
 ("spawn-room-first-wins", M, "match rooms.reverse.find? fun r => r.1 == n.type with", "match rooms.find? fun r => r.1 == n.type with"),
 ("spawn-no-pick-draw", M, "let (pick, r) := rng.next 0 cands.size", "let (pick, r) := ((0 : Int), rng)"),
 ("scan-no-platform-ground", M, "(solidTile tiles x bestY || (match tiles.get? x bestY with | some t => tileSolidTop t.type | none => false)) &&", "solidTile tiles x bestY &&"),
 ("scan-two-rows-above", M, "[1, 2, 3].all fun k => match tiles.get? x (bestY - k) with", "[1, 2].all fun k => match tiles.get? x (bestY - k) with"),
 ("scan-left-nine", M, "while x > hx - 10 do", "while x > hx - 9 do"),
 ("scan-right-nine", M, "while x < hx + 10 do", "while x < hx + 9 do"),
 ("attempt-threshold-19", M, "    if attempt < 20 then", "    if attempt < 19 then"),
 ("attempt-margin-zero", M, "if n < bestX - 1 || n > bestX + 1 then", "if n < bestX || n > bestX then"),
 ("attempts-29", M, "for attempt in [:30] do", "for attempt in [:29] do"),
 ("search-ring-from-21", M, "for ring in [20:500] do", "for ring in [21:500] do"),
 ("search-sides-swapped", M, "spawnX := if side == 0 then bestX + (ring : Int) * 2 else bestX - (ring : Int) * 2", "spawnX := if side == 0 then bestX - (ring : Int) * 2 else bestX + (ring : Int) * 2"),
 ("search-bounds-eleven", M, "if spawnX > 10 && spawnX < w.maxTilesX - 10 then", "if spawnX > 11 && spawnX < w.maxTilesX - 10 then"),
 ("search-top-clamp", M, "if top < 10 then top := 10", "if top < 9 then top := 9"),
 ("search-bottom-clamp-missing", M, "if bottom > w.worldSurface then bottom := w.worldSurface", "pure ()"),
 ("search-liquid-two-rows", M, "let liquidAbove := [3, 2, 1].any fun k", "let liquidAbove := [3, 2].any fun k"),
 ("search-solid-rect-two-rows", M, "(spawnX - 1) (spawnX + 1) (y - 3) (y - 1)", "(spawnX - 1) (spawnX + 1) (y - 2) (y - 1)"),
 ("search-ignores-players", M, "found := !playerSees players (screenRect spawnX y)", "found := true"),
 ("search-inactive-solid", M, "if t.active && !t.inactive && tileSolid t.type then\n                    let liquidAbove", "if t.active && tileSolid t.type then\n                    let liquidAbove"),
 ("newnpc-worthy-draw-missing", M, "(if w.flags.getGoodWorld then 3 else 2)", "2"),
 ("newnpc-one-draw", M, "(if w.flags.getGoodWorld then 3 else 2)", "(if w.flags.getGoodWorld then 2 else 1)"),
 ("birth-direction-swapped", M, "if spawnX < bestX then 1 else if spawnX > bestX then -1 else 0", "if spawnX < bestX then -1 else if spawnX > bestX then 1 else 0"),
 ("birth-default-direction-one", M, "else if spawnX > bestX then -1 else 0", "else if spawnX > bestX then -1 else 1"),
 ("tile-solid-null-false", M, "  | none => true\n  | some t => t.active && !t.inactive && tileSolid t.type && !tileSolidTop t.type && !t.halfBrick && t.slope == 0", "  | none => false\n  | some t => t.active && !t.inactive && tileSolid t.type && !tileSolidTop t.type && !t.halfBrick && t.slope == 0"),
 ("tile-solid-halfbrick-ok", M, "&& !t.halfBrick && t.slope == 0", "&& t.slope == 0"),
 ("tile-solid-slope-ok", M, "&& !t.halfBrick && t.slope == 0", "&& !t.halfBrick"),
 ("tiles-bottom-bound", M, "y2 ≥ maxTilesY - 40", "y2 ≥ maxTilesY - 39"),
 ("tiletable-dirt-not-solid", TT, "def solidTypes : List Nat := [0, ", "def solidTypes : List Nat := ["),
]
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def one(name, module, old, new):
    d = ROOT / "controls" / name; d.mkdir(parents=True, exist_ok=True)
    src = (BASE / (module.replace(".", "/") + ".lean")).read_text()
    if src.count(old) != 1:
        return dict(name=name, error=f"pattern count {src.count(old)}", allBuilt=False, detected=False)
    m = d / "src" / (module.replace(".", "/") + ".lean"); m.parent.mkdir(parents=True, exist_ok=True); m.write_text(src.replace(old, new))
    ok, what = build_replay.build(d / "replay", ROOT / "TravelReplay.lean", {module: m}, share=ROOT / "build-replay")
    rec = dict(name=name, old=old, new=new, sourceSha256=sha(m), allBuilt=ok)
    if not ok:
        rec.update(stage=what, detected=False); return rec
    args = [what, f"{SH}/shop-scenarios.json", f"{SH}/native.json", f"{SP}/spawn-scenarios.json", f"{SP}/native.json", f"{UN}/unspawn-scenarios.json", f"{UN}/native.json", f"{S2}/spawn2-scenarios.json", f"{S2}/native.json", f"{CA}/canadd-scenarios.json", f"{CA}/native.json"]
    args = [what] + [str(ROOT / a) for a in args[1:]]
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
