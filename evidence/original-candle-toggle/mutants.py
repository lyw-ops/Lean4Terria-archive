"""Compiled negative controls for `OriginalCandlePlacement`.

Each mutant is the production module source with one text edit. `build.py` elaborates it with the root's module
setup, compiles it, links `candle-sweep`, re-elaborates the private session copy and `Replay.lean` against the
mutant olean and links `candle-replay`. A mutant only counts when every step compiled and linked and a driver
then exited with a MISMATCH against the native data. The unmodified source goes through the same pipeline as the
control (`control-unmodified`) and must pass everything.

usage: mutants.py [name ...]
"""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE))
import build as pipeline

# scenarios the production build passes with zero tolerance (cursor_candle is a reported session-level difference)
TIMELINES = ("shadow_surfaces", "water_hold", "peace_last_scan", "switch_while_held", "tap_then_move", "x_candle_use")

MUTANTS = [
    ("reach-range-y-4", "tileRangeY 4 instead of 3",
     [("def inReach (body : Body) (cell : Cell) : Bool := inToolRange body cell 5 3 0",
       "def inReach (body : Body) (cell : Cell) : Bool := inToolRange body cell 5 4 0")]),
    ("reach-not-tested", "PlaceThing_Tiles places at any distance",
     [("  if !inReach body cell then return idle\n", "")]),
    ("anchor-any-solid-tile", "a plain solid tile counts as a table top",
     [("  if rules.solid && rules.solidTop then return true\n  return isTable id && below.shape == .full",
       "  if rules.solid then return true\n  return isTable id && below.shape == .full")]),
    ("anchor-table-only", "only Main.tileTable anchors (tileSolid && tileSolidTop tiles such as metal bars do not)",
     [("  if rules.solid && rules.solidTop then return true\n  return isTable id && below.shape == .full",
       "  return isTable id && below.shape == .full")]),
    ("anchor-platform-any-frame", "a platform anchors with any frame (stair frames included)",
     [("    return below.shape != .halfBlock && platformProperTopFrame (below.frame.getD (0, 0)).1\n  if rules.solid && rules.solidTop",
       "    return below.shape != .halfBlock\n  if rules.solid && rules.solidTop")]),
    ("anchor-half-platform", "a half-brick platform anchors",
     [("    return below.shape != .halfBlock && platformProperTopFrame (below.frame.getD (0, 0)).1\n  if rules.solid && rules.solidTop",
       "    return platformProperTopFrame (below.frame.getD (0, 0)).1\n  if rules.solid && rules.solidTop")]),
    ("anchor-actuated-support", "an actuated support still anchors (active() instead of nactive())",
     [("  let some id := below.id | return false\n  if below.actuated then return false\n  let rules := collision id\n  if rules.platform then",
       "  let some id := below.id | return false\n  let rules := collision id\n  if rules.platform then")]),
    ("platform-frame-top-set", "PlatformProperTopFrame without the 12..16 range",
     [("  (0 ≤ frame && frame ≤ 7) || (12 ≤ frame && frame ≤ 16) || frame == 25 || frame == 26",
       "  (0 ≤ frame && frame ≤ 7) || frame == 25 || frame == 26")]),
    ("liquid-water-forbidden", "water blocks the placement and lava does not",
     [("  !tile.liquid.any fun liquid => liquid.amount > 0 && liquid.kind == .lava",
       "  !tile.liquid.any fun liquid => liquid.amount > 0 && liquid.kind == .water")]),
    ("liquid-lava-allowed", "lava in the target cell is ignored",
     [("  !tile.liquid.any fun liquid => liquid.amount > 0 && liquid.kind == .lava", "  tile.wall == tile.wall")]),
    ("replaceable-uses-canplace-exclusion", "PlaceThing_IsReplaceableBlock excludes 654 instead of 711",
     [("  (isCuttable id && id != 484 && id != 711) ||", "  (isCuttable id && id != 484 && id != 654) ||")]),
    ("occupied-cell-ignored", "an occupied target cell is not tested by PlaceThing_Tiles",
     [("  | some id => if !replaceableTarget id then return idle\n", "  | some _ => pure ()\n")]),
    ("use-animation-20", "useAnimation 20 instead of 15",
     [("def useAnimation : Nat := 15", "def useAnimation : Nat := 20")]),
    ("use-time-15", "useTime 15 instead of 10",
     [("def useTime : Nat := 10", "def useTime : Nat := 15")]),
    ("candle-not-consumed", "the placed candle is not taken from the stack",
     [("  let stack := { stack with count := stack.count - 1 }\n  let timing := timing.setTime useTime",
       "  let timing := timing.setTime useTime")]),
    ("last-candle-keeps-item-time", "the last candle keeps itemTime = useTime instead of itemAnimation",
     [("  let timing := if stack.count == 0 then { timing with itemTime := timing.itemAnimation } else timing\n", "")]),
    ("emptied-stack-removed-at-once", "the emptied stack turns to air in the placing update instead of at animation end",
     [("  return { terrain := placed, timing, stack := some stack, placed := some cell",
       "  return { terrain := placed, timing, stack := (some stack).filter (·.count > 0), placed := some cell")]),
    ("emptied-stack-never-removed", "the emptied stack is never turned to air",
     [("  let remaining := if stack.count == 0 && timing.itemAnimation == 0 then none else some stack",
       "  let remaining := some stack")]),
    ("placed-frame-18", "the candle is written with frameX 18 (the unlit frame)",
     [("with id := some tileId, frame := some (0, 0) }", "with id := some tileId, frame := some (18, 0) }")]),
    ("peace-candle-places-water-candle", "item 3117 creates tile 49",
     [("  | 3117 => some 372", "  | 3117 => some 49")]),
    ("places-with-button-up", "PlaceThing_Tiles does not require controlUseItem",
     [("  if !held || stack.count == 0 || timing.itemAnimation == 0 || timing.itemTime != 0 then return idle",
       "  if stack.count == 0 || timing.itemAnimation == 0 || timing.itemTime != 0 then return idle")]),
    ("places-during-item-time", "PlaceThing_Tiles does not wait for itemTime to reach zero",
     [("  if !held || stack.count == 0 || timing.itemAnimation == 0 || timing.itemTime != 0 then return idle",
       "  if !held || stack.count == 0 || timing.itemAnimation == 0 then return idle")]),
    ("sloped-platform-check-skipped", "CheckOnTable1x1 never removes the placed candle",
     [("  if !staysOnSupport (Grid.ofTerrain placed collision) cell then", "  if false then")]),
    ("sloped-platform-sides-swapped", "CheckOnTable1x1 looks at the wrong neighbour of a sloped platform",
     [("    if blockType below == 3 && platformAt (cell.x - 1) then return true\n    if blockType below == 2 && platformAt (cell.x + 1) then return true",
       "    if blockType below == 3 && platformAt (cell.x + 1) then return true\n    if blockType below == 2 && platformAt (cell.x - 1) then return true")]),
    ("no-platform-reframe", "SquareTileFrame's platform reframing is left out",
     [("  let placed := OriginalPlatformFraming.squarePlatformFrame placed cell.x cell.y\n", "")]),
    ("sound-wrong-cell", "the placement sound is requested at the tile index instead of the pixel position",
     [("sound := some { x := (cell.x : Int) * 16, y := (cell.y : Int) * 16 } }",
       "sound := some { x := (cell.x : Int), y := (cell.y : Int) } }")]),
    ("cut-tile-placed-silently", "a cut tile in the target cell is overwritten without the KillTile branch",
     [("  if tile.id.isSome then\n    return { idle with boundary := some \"candle placement over a tile that TileObject.Place cuts first\" }\n", "")]),
]


def newest(pattern):
    runs = sorted(HERE.glob(pattern))
    assert len(runs) == 1, (pattern, runs)
    return runs[0]


def run_drivers(d, session=True):
    """Returns [(driver, exit code, headline)] for the sweep and every timeline."""
    sweep, facts = newest("sweep-*"), newest("facts-*")
    out = []
    jobs = [("sweep", [d / "candle-sweep", sweep / "world.wld", sweep / "sweep.json", facts / "facts.json"])]
    if session:
        for name in TIMELINES:
            run = newest(f"run-{name}-*")
            jobs.append((name, [d / "candle-replay", run / "world.wld", run / "native.json"]))
    for name, args in jobs:
        result = subprocess.run(list(map(str, args)), capture_output=True, text=True, timeout=900)
        text = result.stdout + result.stderr
        (d / f"run-{name}.log").write_text(text)
        lines = [line for line in text.splitlines() if line.startswith(("PASS", "uncaught exception"))]
        out.append((name, result.returncode, (lines[0] if lines else text[-300:])[:400]))
    return out


def judge(entry):
    name, mistake, edits = entry
    d, ok, why = pipeline.build(name, edits)
    result = dict(name=name, mistake=mistake, compiledAndLinked=ok)
    if not ok:
        result.update(detected=False, note=why + " (not counted)")
        return result
    runs = run_drivers(d)
    rejected = [dict(driver=n, first=line) for n, code, line in runs if code != 0]
    for r in rejected:
        assert "MISMATCH" in r["first"], (name, r)
    result.update(detected=bool(rejected), rejectedBy=[r["driver"] for r in rejected],
                  firstDifference=rejected[0] if rejected else None, all=rejected)
    return result


if __name__ == "__main__":
    wanted = set(sys.argv[1:])
    d, ok, why = pipeline.build("control-unmodified")
    assert ok, why
    control = run_drivers(d)
    print("control-unmodified", [(n, code) for n, code, _ in control], flush=True)
    assert all(code == 0 for _, code, _ in control), control
    todo = [m for m in MUTANTS if not wanted or m[0] in wanted]
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(judge, todo))
    for r in results:
        print(("DETECTED " if r["detected"] else "MISSED   ") + r["name"], "|", r.get("rejectedBy"), "|",
              (r.get("firstDifference") or {}).get("first", r.get("note", ""))[:230], flush=True)
    out = HERE / "mutation-results.json"
    previous = json.loads(out.read_text()) if out.exists() and wanted else {}
    merged = {r["name"]: r for r in previous.get("mutants", [])}
    merged.update({r["name"]: r for r in results})
    out.write_text(json.dumps(dict(control=[dict(driver=n, exit=code, line=line) for n, code, line in control],
                                   mutants=list(merged.values())), indent=1) + "\n")
    counted = [r for r in merged.values() if r["compiledAndLinked"]]
    print(len(counted), "compiled and linked;", sum(r["detected"] for r in counted), "rejected at runtime")
