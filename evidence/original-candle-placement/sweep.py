"""Decision sweeps of the original candle placement on the private host. SLICES, not whole updates.

Both parts run after the real world load, a real `Player.Spawn` and one real `Player.Update`; afterwards no
update runs, the stream writes the declared fixture cells and player fields and calls one original method per case.

Part A "preview" (side-effect free): `Player.UpdatePlacementPreview(inventory[0])`, which reaches
  `FigureOutWhatToPlace` → `TileObjectData.CustomPlace` → `TileObject.CanPlace(tileTargetX, tileTargetY, type, style,
  direction, out _, onlyCheck: true, forcedRandom)`. Read back: `TileObject.objectPreview.Active`, `[0, 0]` (the
  object cell: 1 valid, 2 invalid) and `[0, 1]` (the bottom anchor cell).
Part B "place": `Player.PlaceThing_Tiles(true)` with the player fields a running animation leaves
  (itemAnimation 14/15, itemTime 0, controlUseItem true). Read back: the `PlaceThing_Tiles_PlaceIt` entry counter,
  `KillTile` / `NewItem` / PlaceIt-sound counters, `Main.rand`'s cursor and table hash-free copy (cursor only),
  itemTime / itemTimeMax and the two cells.

Every case is declared here (nothing is derived from an original output); `Sweep.lean` evaluates the same cases
with `OriginalCandlePlacement` on the same world file.
usage: sweep.py
"""
import json
import struct
from candlelib import *

FACTS = json.loads(sorted(HERE.glob("facts-*/facts.json"))[-1].read_text())
WATER, PEACE, SHADOW = 148, 3117, 5322
PLAYER_TILE = (3246, 566)
BODY0 = (PLAYER_TILE[0] * 16 - 2.0, PLAYER_TILE[1] * 16 - 42.0)
ARENA = (3232, 552, 3260, 574)            # cleared to air (walls kept) before the cases
CELL = (3243, 560)                        # the fixed cell of part A and of the gate cases of part B
WORKBENCH = dict(type=18, frameX=0, frameY=0)
PLATFORM = dict(type=19, frameX=90, frameY=0)
TILE_COUNT = 754


def f32bits(x):
    return struct.unpack("<I", struct.pack("<f", x))[0]


def spec(base, **extra):
    out = dict(base)
    out.update(extra)
    return out


def cases():
    out = []
    x, y = CELL
    empty = dict(type=None)

    def preview(note, cell, below, item=WATER, direction=1):
        out.append(dict(kind="preview", note=note, item=item, cell=[x, y], direction=direction,
                        edits=[spec(cell, x=x, y=y), spec(below, x=x, y=y + 1)]))

    # A1: every tile id as the support, full shape, frame (0, 0).
    for t in range(TILE_COUNT):
        preview("support", empty, dict(type=t))
    # A2: every tile id in the object cell over a work bench.
    for t in range(TILE_COUNT):
        preview("occupant", dict(type=t), WORKBENCH)
    # A3: shape and actuation of the support for every table / solid-top / platform id and a spread of others.
    special = sorted(set(FACTS["Main.tileTable"]["true"]) | set(FACTS["Main.tileSolidTop"]["true"])
                     | set(FACTS["Sets.Platforms"]["true"]) | {0, 1, 2, 30, 44, 54, 189, 355, 380})
    for t in special:
        for shape in (dict(half=True), dict(slope=1), dict(slope=2), dict(slope=3), dict(slope=4), dict(inActive=True)):
            preview("support-shape", empty, spec(dict(type=t), **shape))
    # A4: platform frames (frameX / 18 from -1 to 36) for every platform id and shape.
    for t in FACTS["Sets.Platforms"]["true"]:
        for frame in range(-1, 37):
            for shape in (dict(), dict(half=True), dict(slope=1), dict(slope=2)):
                preview("platform-frame", empty, spec(dict(type=t, frameX=frame * 18, frameY=0), **shape))
    for offset in (1, 17, 19, 35, 143, 145, 215, 217):   # frameX not on an 18 boundary
        preview("platform-frame-offset", empty, dict(type=19, frameX=offset, frameY=0))
    # A5: liquids in the object cell and in the support cell, all three candles.
    for item in (WATER, PEACE, SHADOW):
        for kind in range(4):
            for amount in (0, 1, 128, 255):
                preview("liquid", dict(type=None, liquid=amount, liquidType=kind), WORKBENCH, item=item)
        for kind in range(4):
            preview("liquid-below", empty, spec(WORKBENCH, liquid=255, liquidType=kind), item=item)
            preview("liquid-occupant", dict(type=51, liquid=255, liquidType=kind), WORKBENCH, item=item)
    # A6: walls, facing, the three candles on each ordinary surface.
    for item in (WATER, PEACE, SHADOW):
        for direction in (1, -1):
            for below in (WORKBENCH, PLATFORM, dict(type=14, frameX=18, frameY=0), dict(type=1), dict(type=None)):
                for wall in (0, 7):
                    preview("surface", dict(type=None, wall=wall), spec(below, wall=wall), item=item, direction=direction)
    for e in out:
        for cell in e["edits"]:
            cell.setdefault("liquid", 0)
            cell.setdefault("liquidType", 0)

    def place(note, cell, edits, body=BODY0, item=WATER, stack=5, direction=1):
        for c in edits:
            c.setdefault("liquid", 0)
            c.setdefault("liquidType", 0)
        out.append(dict(kind="place", note=note, item=item, stack=stack, cell=list(cell), direction=direction,
                        body=[f32bits(body[0]), f32bits(body[1])], edits=edits))

    # B1: reach. A platform under every cell of the reach rectangle and two cells beyond, four body positions.
    for body in (BODY0, (BODY0[0] + 2.5, BODY0[1]), (BODY0[0] + 15.75, BODY0[1] - 7.25), (BODY0[0] - 13.0, BODY0[1] + 15.5)):
        lx = int(body[0] / 16) - 5 - 2
        hx = int(-(-(body[0] + 20) // 16)) - 1 + 5 + 2
        ly = int(body[1] / 16) - 3 - 2
        hy = int(-(-(body[1] + 42) // 16)) - 1 + 3 + 2
        for cx in range(lx, hx + 1):
            for cy in range(ly, hy + 1):
                place("reach", (cx, cy), [dict(type=None, x=cx, y=cy), spec(PLATFORM, x=cx, y=cy + 1)], body=body)
    # B2: every tile id in the target cell over a platform (PlaceThing_IsReplaceableBlock, then CanPlace, then
    # TileObject.Place's KillTile of a cut tile). A lone platform is a physically valid fixture.
    for t in range(TILE_COUNT):
        place("occupant", CELL, [dict(type=t, x=x, y=y), spec(PLATFORM, x=x, y=y + 1)])
    # B3: liquids in an empty target (PlaceThing_Tiles_IsBlockedByLava), all three candles.
    for item in (WATER, PEACE, SHADOW):
        for kind in range(4):
            for amount in (0, 1, 255):
                place("liquid", CELL, [dict(type=None, x=x, y=y, liquid=amount, liquidType=kind), spec(PLATFORM, x=x, y=y + 1)], item=item)
    # B4: physically complete surfaces (so SquareTileFrame keeps them), the three candles, both facings, last candle.
    stone = dict(type=1)

    def workbench(col):          # 2x1 work bench with (x, y + 1) as its column `col`, on stone
        left = x - col
        return [dict(type=18, frameX=18 * i, frameY=0, x=left + i, y=y + 1) for i in range(2)] + \
               [spec(stone, x=left + i, y=y + 2) for i in range(2)]

    def table(col):              # 3x2 table with (x, y + 1) as column `col` of its top row, on stone
        left = x - col
        return [dict(type=14, frameX=18 * i, frameY=18 * j, x=left + i, y=y + 1 + j) for i in range(3) for j in range(2)] + \
               [spec(stone, x=left + i, y=y + 3) for i in range(3)]

    surfaces = [("workbench-left", workbench(0)), ("workbench-right", workbench(1)),
                ("table-left", table(0)), ("table-middle", table(1)), ("table-right", table(2)),
                ("platform", [spec(PLATFORM, x=x, y=y + 1)]),
                ("platform-row", [dict(type=19, frameX=f, frameY=0, x=x + i, y=y + 1) for i, f in ((-1, 36), (0, 0), (1, 18))]),
                ("platform-stale-frame", [dict(type=19, frameX=0, frameY=0, x=x, y=y + 1)]),
                ("platform-stair-frame", [dict(type=19, frameX=144, frameY=0, x=x, y=y + 1)]),
                ("platform-half", [dict(type=19, frameX=90, frameY=0, half=True, x=x, y=y + 1)]),
                ("platform-slope1-alone", [dict(type=19, frameX=90, frameY=0, slope=1, x=x, y=y + 1)]),
                ("platform-slope2-alone", [dict(type=19, frameX=90, frameY=0, slope=2, x=x, y=y + 1)]),
                ("platform-slope1-flat-right", [dict(type=19, frameX=90, frameY=0, slope=1, x=x, y=y + 1),
                                                dict(type=19, frameX=90, frameY=0, x=x + 1, y=y + 1)]),
                ("platform-slope2-flat-left", [dict(type=19, frameX=90, frameY=0, slope=2, x=x, y=y + 1),
                                               dict(type=19, frameX=90, frameY=0, x=x - 1, y=y + 1)]),
                ("platform-slope1-flat-left", [dict(type=19, frameX=90, frameY=0, slope=1, x=x, y=y + 1),
                                               dict(type=19, frameX=90, frameY=0, x=x - 1, y=y + 1)]),
                ("platform-slope2-flat-right", [dict(type=19, frameX=90, frameY=0, slope=2, x=x, y=y + 1),
                                                dict(type=19, frameX=90, frameY=0, x=x + 1, y=y + 1)]),
                ("stone", [spec(stone, x=x, y=y + 1)]), ("air", []),
                ("metal-bar", [dict(type=239, frameX=0, frameY=0, x=x, y=y + 1), spec(stone, x=x, y=y + 2)]),
                ("actuated-platform", [dict(type=19, frameX=90, frameY=0, inActive=True, x=x, y=y + 1)])]
    for item in (WATER, PEACE, SHADOW):
        for direction in (1, -1):
            for name, cells in surfaces:
                for stack in (5, 1):
                    place("surface:" + name, CELL, [dict(type=None, x=x, y=y)] + [dict(c) for c in cells], item=item,
                          stack=stack, direction=direction)
    return out


def build(world, sweep):
    s = load_world(world)
    s.setf("Main", "ignoreErrors", "bool", False)
    s.callstatic("Terraria.Lighting", "Initialize")
    s.callstatic("Terraria.Main", "ProbeInitUnloadedGoreAssets")
    s.setf("player", "position", "vec2", BODY0)
    s.setf("player", "velocity", "vec2", (0, 0))
    s.setf("player", "fallStart", "i32", int(BODY0[1]) // 16)
    s.setf("player", "immune", "bool", True)
    s.setf("player", "immuneTime", "i32", 1_000_000)
    s.setinv(0, WATER, 5)
    s.setf("Main", "screenWidth", "i32", 1920)
    s.setf("Main", "screenHeight", "i32", 1080)
    s.setf("Main", "screenPosition", "vec2", (BODY0[0] + 10 - 960, BODY0[1] + 21 - 540))
    s.setf("Main", "mouseX", "i32", 960)
    s.setf("Main", "mouseY", "i32", 400)
    s.swap("UpdatePlayers")
    s.calli("Update", WHO)                      # one real update: ResetEffects, tile ranges, selected slot 0
    # Declared arena: air (walls and liquids as loaded).
    x0, y0, x1, y1 = ARENA
    for ax in range(x0, x1 + 1):
        for ay in range(y0, y1 + 1):
            set_tile(s, dict(x=ax, y=ay, type=None))
    s.dump2("arena", x0, y0, x1, y1)
    for index, case in enumerate(sweep):
        k = str(index)
        for cell in case["edits"]:
            set_tile(s, cell)
        s.setinv(0, case["item"], case.get("stack", 5))
        s.setf("player", "direction", "i32", case["direction"])
        sets(s, "Terraria.Player", "tileTargetX", "i32", case["cell"][0])
        sets(s, "Terraria.Player", "tileTargetY", "i32", case["cell"][1])
        if case["kind"] == "preview":
            s.setf("player", "itemAnimation", "i32", 0)
            player_reg(s); regf(s, "inventory"); regidx(s, 0)
            s.callm2("pv", "player", "UpdatePlacementPreview", [("reg", None)])
            sf2reg(s, "Terraria.TileObject", "objectPreview")
            s.callm2(k + ".active", "reg", "get_Active", [], ret="bool")
            sf2reg(s, "Terraria.TileObject", "objectPreview")
            s.callm2(k + ".cell", "reg", "get_Item", [("i32", 0), ("i32", 0)], ret="i32")
            sf2reg(s, "Terraria.TileObject", "objectPreview")
            s.callm2(k + ".anchor", "reg", "get_Item", [("i32", 0), ("i32", 1)], ret="i32")
        else:
            body = tuple(struct.unpack("<f", struct.pack("<I", b))[0] for b in case["body"])
            s.setf("player", "position", "vec2", body)
            for name, value in (("itemAnimation", 14), ("itemAnimationMax", 15), ("itemTime", 0), ("itemTimeMax", 0)):
                s.setf("player", name, "i32", value)
            s.setf("player", "controlUseItem", "bool", True)
            s.swap("UpdatePlayers")
            s.callm2(k + ".cursor0", "static", "ProbeRandomCursor", [], ret="i32", static_type="Terraria.Main")
            for name in ("PlaceIt", "KillTile", "NewItem", "PlaceItSound", "CheckOnTable", "ObjectPlace", "CanPlace"):
                s.gets(f"{k}.before.{name}", "Terraria.Main", "ProbeCount" + name, "i32")
            s.callm2("pt", "player", "PlaceThing_Tiles", [("bool", True)])
            for name in ("PlaceIt", "KillTile", "NewItem", "PlaceItSound", "CheckOnTable", "ObjectPlace", "CanPlace"):
                s.gets(f"{k}.after.{name}", "Terraria.Main", "ProbeCount" + name, "i32")
            s.callm2(k + ".cursor1", "static", "ProbeRandomCursor", [], ret="i32", static_type="Terraria.Main")
            s.getf(k + ".itemTime", "player", "itemTime", "i32")
            s.getf(k + ".itemTimeMax", "player", "itemTimeMax", "i32")
            s.gets(k + ".blockMouse", "Terraria.Main", "blockMouse", "bool")
            cx, cy = case["cell"]
            s.dump2(k + ".cells", cx - 1, cy, cx + 1, cy + 1)
        # Restore the declared arena cells of this case.
        for cell in case["edits"]:
            set_tile(s, dict(x=cell["x"], y=cell["y"], type=None, liquid=0, liquidType=0))
    return s


if __name__ == "__main__":
    sweep = cases()
    with private_run("sweep") as run:
        print("capturing", run, len(sweep), "cases", flush=True)
        world = fixture_copy(run)
        world_hash = sha(world)
        host = make_host(run)
        add_instrumentation(run, host)
        s = build(world, sweep)
        binary, log = native_process(host, run, s.end())
        assert sha(world) == world_hash
        flat = flatten(s.decode(binary))
        rows = []
        for index, case in enumerate(sweep):
            k = str(index)
            if case["kind"] == "preview":
                native = dict(active=flat[k + ".active"], cell=flat[k + ".cell"], anchor=flat[k + ".anchor"])
            else:
                cx, cy = case["cell"]
                delta = {name: flat[f"{k}.after.{name}"] - flat[f"{k}.before.{name}"]
                         for name in ("PlaceIt", "KillTile", "NewItem", "PlaceItSound", "CheckOnTable", "ObjectPlace", "CanPlace")}
                native = dict(delta, cursorBefore=flat[k + ".cursor0"], cursorAfter=flat[k + ".cursor1"],
                              itemTime=flat[k + ".itemTime"], itemTimeMax=flat[k + ".itemTimeMax"],
                              blockMouse=flat[k + ".blockMouse"], cells=cell_rows(flat[k + ".cells"], (cx - 1, cy, cx + 1, cy + 1)))
            rows.append(dict(case, native=native))
        report = dict(description=__doc__, world=str(WORLD_FIXTURE.relative_to(HERE.parent)), worldSha256=world_hash,
                      serverSha256=sha(RESOURCES / "TerrariaServer.exe"), loadSeed=LOAD_SEED,
                      arena=list(ARENA), arenaCells=cell_rows(flat["arena"], ARENA), rows=rows)
        exclusive(run / "sweep.json", json.dumps(report, separators=(",", ":")).encode())
        previews = [r for r in rows if r["kind"] == "preview"]
        places = [r for r in rows if r["kind"] == "place"]
        print("preview", len(previews), "valid", sum(1 for r in previews if r["native"]["cell"] == 1 and r["native"]["anchor"] == 1))
        print("place", len(places), "PlaceIt", sum(r["native"]["PlaceIt"] for r in places),
              "KillTile", sum(r["native"]["KillTile"] for r in places),
              "cursor moved", sum(1 for r in places if r["native"]["cursorBefore"] != r["native"]["cursorAfter"]))
