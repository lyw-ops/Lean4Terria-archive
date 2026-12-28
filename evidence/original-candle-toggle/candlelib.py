"""Shared host helpers for the candle toggle evidence (private runs under this directory only; private copy of
`.lake/original-candle-placement/candlelib.py` with more entry counters).

Host: a private physical copy of the installed 1.4.5.8 `TerrariaServer.exe` run by a private copy of the game's own
Mono launcher (the same headless host as `.lake/client-caller-integration`): `Main.myPlayer = 1`, `netMode 0`,
`Main.dedServ = true`, writes confined to the run directory, the Steam tree and real saves unreadable.
"""
from contextlib import contextmanager
import json
from pathlib import Path
import struct
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from base_probe import add_instrumentation, load_world, make_host
from capture_opening import GUC0, LOAD_SEED, parse_world, WHO, bstr, player_reg, rng_capture, scan
from craftlib import regsetf, sets
from forestlib import sf2reg, regidx, regf, regval, regstr, cells2
from meleelib import npc_reg
from safeio import RESOURCES, WORLD, checked, exclusive, native_process, regular, sha

WORLD_FIXTURE = HERE.parent / "forest-desktop-integration/mechanic-hurt/post-skeletron.wld"
COUNTERS = ("ItemCheck", "PlaceThingTiles", "PlaceIt", "PlaceItSound", "StartUse", "UseSound", "HeldLight",
            "CanPlace", "ObjectPlace", "KillTile", "PlaceTile", "CheckOnTable", "SquareTileFrame", "NewDust",
            "NewItem", "TileInteractionsUse", "PickTile", "Select", "SelectionChanged", "SelectSound",
            "DropItemCheck", "DropSelectedItem", "ResetEffects",
            "LookForTileInteractions", "TileInteractionsCheck", "TileInteractionsMouseOver", "UpdateReleaseUseTile",
            "ManageRightClick", "TileFrame", "SendTileSquare", "PlaySound")
STREAMS = ("UpdatePlayers", "SpawnNPC", "UpdateNPCs", "UpdateTime")


@contextmanager
def private_run(phase):
    checked(HERE)
    run = Path(tempfile.mkdtemp(prefix=phase + "-", dir=HERE))
    originals = [RESOURCES / "Terraria.exe", RESOURCES / "TerrariaServer.exe", RESOURCES / "FNA.dll", WORLD, WORLD_FIXTURE]
    before = {str(p): sha(p) for p in originals}
    try:
        yield run
    finally:
        after = {str(p): sha(p) for p in originals}
        exclusive(run / "input-integrity.json", (json.dumps({"before": before, "after": after}, indent=2) + "\n").encode())
        if after != before:
            raise RuntimeError("an original source hash changed during the run")


def fixture_copy(run, source=WORLD_FIXTURE):
    data = regular(source).read_bytes()
    _, header, _ = parse_world(data)
    assert header["seedText"] == "42" and header["gameMode"] == 0 and not header["hardMode"]
    destination = run / "world.wld"
    exclusive(destination, data)
    return destination


def tile_reg(s, x, y):
    """L_REG = Main.tile[x, y] (Tilemap.Get)."""
    sf2reg(s, "Terraria.Main", "tile")
    s.callm2("_tile", "reg", "Get", [("i32", x), ("i32", y)], ret="reg")


def set_tile(s, t):
    """Declared fixture cell. Keys: x, y and any of type (None clears), frameX, frameY, half, slope, inActive,
    wall, liquid (0..255), liquidType (0 water, 1 lava, 2 honey, 3 shimmer)."""
    x, y = t["x"], t["y"]
    if "type" in t:
        if t["type"] is None:
            tile_reg(s, x, y)
            s.callm2("_a", "reg", "active", [("bool", False)])
        else:
            s.tile(dict(x=x, y=y, type=t["type"], halfBrick=t.get("half", False), slope=t.get("slope", 0),
                        inActive=t.get("inActive", False), frameX=t.get("frameX", 0), frameY=t.get("frameY", 0)))
    if "wall" in t:
        s.setwall(x, y, t["wall"])
    if "liquid" in t:
        tile_reg(s, x, y)
        regsetf(s, "liquid", "u8", t["liquid"])
        tile_reg(s, x, y)
        s.callm2("_l", "reg", "liquidType", [("i32", t.get("liquidType", 0))])


def counters(s, label):
    for name in COUNTERS:
        s.gets(f"{label}.count.{name}", "Terraria.Main", "ProbeCount" + name, "i32")


def rng(s, label):
    rng_capture(s, label)
    s.callm2(label + "cursor", "static", "ProbeRandomCursor", [], ret="i32", static_type="Terraria.Main")


def flatten(decoded):
    return {k: v["ret"] if isinstance(v, dict) and "ret" in v else v for k, v in decoded}


def bits(v):
    return [x & 0xffffffff for x in v] if isinstance(v, (list, tuple)) else v


def cell_rows(raw, region):
    x0, y0, x1, y1 = region
    cells = cells2(raw, x0, y0, x1, y1)
    return [[x, y, c["type"], int(c["active"]), int(c["half"]), c["slope"], int(c["inActive"]), c["frameX"], c["frameY"],
             c["wall"], c["liquid"], c["liquidType"]] for (x, y), c in sorted(cells.items())]
