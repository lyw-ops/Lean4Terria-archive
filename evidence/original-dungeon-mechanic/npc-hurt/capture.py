"""Capture Dungeon Slimes (NPC 71) from the original Classic seed-42 dungeon.

Modes
  scout       natural frames with only the spawn hooks read back (finds a natural birth)
  natural     the same frames with every type-71 NPC update recorded
  controlled  NPC.NewNPC(71) births at anchors, then ordinary frames without natural spawning
  arena       controlled births on edited private terrain (platforms, slopes, half blocks)

The world is a private copy of the fixture with only `downedBoss3` set. Frames run the
original spawn, NPC, projectile, time and scene phases in the desktop order; the fixed
player is not updated (no client death and respawn camera).
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import struct
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from base_probe import PLAYER, add_instrumentation, load_world, make_host, object_at, parse_log
from capture_opening import CLOCK, GUC0, SEED42_SHA, WHO, bstr, clock, draws_between, parse_world, player_reg, rng_capture, scan, snapshot
from forestlib import cells2
from meleelib import npc_reg, spawn_npc
from safeio import WORLD, exclusive, native_process, private_run, regular, sha

TYPE = 71
# Slots 0 and 1 hold the saved Old Man and Guide of the fixture world.
BIRTH_SLOT = 2
BIRTH_FIELDS = {
    "active": "bool", "type": "i32", "netID": "i32", "aiStyle": "i32", "direction": "i32",
    "directionY": "i32", "spriteDirection": "i32", "target": "i32", "oldTarget": "i32",
    "timeLeft": "i32", "position": "vec2", "width": "i32", "height": "i32",
    "noGravity": "bool", "noTileCollide": "bool", "life": "i32", "lifeMax": "i32",
    "damage": "i32", "defDamage": "i32", "defense": "i32", "defDefense": "i32",
    "scale": "f32", "value": "f32", "knockBackResist": "f32", "alpha": "i32",
    "npcSlots": "f32", "netUpdate": "bool", "rarity": "i32",
}

# Arena edits: (x offset, y offset, tile type, half, slope) relative to the anchor floor row.
# Every arena first clears dx -18..18 on rows -8..-1 (walls are kept) and lays pink dungeon
# brick (44) on the floor row. Tile 19 is the wooden platform.
CLEAR = [(dx, dy, None, False, 0) for dx in range(-18, 19) for dy in range(-8, 0)] + \
        [(dx, 0, 44, False, 0) for dx in range(-18, 19)]
ARENAS = {
    "flat": [],
    # Platform shelves three rows above the floor on both sides, a short one higher up.
    "platform": [(dx, -3, 19, False, 0) for dx in list(range(-15, -3)) + list(range(4, 16))] +
                [(dx, -6, 19, False, 0) for dx in range(-3, 4)],
    # Ramps of slopes rising away from the anchor on both sides, half blocks at the far ends,
    # and a sloped ceiling piece above the left ramp.
    "slope": [(5 + i, -1 - i, 44, False, 1) for i in range(4)] +
             [(6 + i, -1 - i, 44, False, 0) for i in range(4)] + [(dx, -4, 44, False, 0) for dx in range(10, 19)] +
             [(-5 - i, -1 - i, 44, False, 2) for i in range(4)] +
             [(-6 - i, -1 - i, 44, False, 0) for i in range(4)] + [(dx, -4, 44, False, 0) for dx in range(-18, -9)] +
             [(dx, -5, 44, True, 0) for dx in (15, 16, -15, -16)] +
             [(-7, -8, 44, False, 3), (-8, -8, 44, False, 4)],
    # Low steps on the sliding path: a half block, then slope-topped one-tile rises, alternating.
    "step": [(dx, -1, 44, True, 0) for dx in (3, 4, -3, -4)] +
            [(5, -1, 44, False, 1), (-5, -1, 44, False, 2)] + [(dx, -1, 44, False, 0) for dx in range(6, 19)] +
            [(dx, -1, 44, False, 0) for dx in range(-18, -5)] +
            [(dx, -2, 44, True, 0) for dx in (9, 10, -9, -10)] + [(11, -2, 44, False, 1), (-11, -2, 44, False, 2)] +
            [(dx, -2, 44, False, 0) for dx in range(12, 19)] + [(dx, -2, 44, False, 0) for dx in range(-18, -11)],
}


def world_copy(run):
    original = regular(WORLD).read_bytes()
    assert sha(WORLD) == SEED42_SHA
    fmt, h, offsets = parse_world(original)
    assert fmt["version"] == 326 and h["seedText"] == "42" and h["gameMode"] == 0
    assert not h["hardMode"] and not h["downedBoss3"]
    data = bytearray(original)
    data[offsets["downedBoss3"]] = 1
    assert parse_world(data)[1] == dict(h, downedBoss3=True)
    destination = run / "dungeon.wld"
    exclusive(destination, data)
    return destination, h


def build(world, args, box):
    s = load_world(world)
    x, y = args.player
    s.setf("player", "position", "vec2", (x * 16 - 2, y * 16 - 42))
    scan(s, "dungeon")
    s.callm2("initialDungeonTiles", "reg", "get_DungeonTileCount", [], ret="i32")
    player_reg(s)
    s.callm2("dungeonBiomes", "reg", "UpdateBiomes", [])
    player_reg(s)
    s.callm2("initialZoneDungeon", "reg", "get_ZoneDungeon", [], ret="bool")
    s.dump_arr("canContain", "Terraria.ID.NPCID+Sets", "SlimeCanContainItems", "bool")
    if args.mode in ("controlled", "arena"):
        bx, by = args.anchor
        for dx, dy, kind, half, slope in (CLEAR + ARENAS[args.arena] if args.arena else []):
            s.tile(dict(x=bx + dx, y=by + dy, type=kind or 0, active=kind is not None, halfBrick=half, slope=slope,
                        frameX=0, frameY=0))
        s.swap("probeSpawn")
        spawn_npc(s, "birth", bx * 16 + 8, by * 16, TYPE)
        snapshot(s, "birthState", lambda s: npc_reg(s, BIRTH_SLOT), BIRTH_FIELDS)
    s.dump2("tiles", *box)
    s.dump_arr("tileSolid", "Terraria.Main", "tileSolid", "bool")
    s.dump_arr("tileSolidTop", "Terraria.Main", "tileSolidTop", "bool")
    s.dump_arr("platforms", "Terraria.ID.TileID+Sets", "Platforms", "bool")
    s.swap("UpdateNPCs")
    if not args.mode == "scout":
        rng_capture(s, "initial.")
    for frame in range(1, args.frames + 1):
        prefix = str(frame)
        if args.away and frame == args.away[0]:
            # Despawn probe: move the fixed player away before this frame's phases.
            ax, ay = args.away[1:]
            s.setf("player", "position", "vec2", (ax * 16 - 2, ay * 16 - 42))
        s.callstatic("Terraria.NPC", "UpdateProtectedSpawnSlots")
        s.b += (bytes([84]) + bstr("Terraria.Main, TerrariaServer") + bstr("_gameUpdateCount")
                + struct.pack("<I", GUC0 + frame))
        if args.mode in ("natural", "scout"):
            s.swap("SpawnNPCs")
            s.callm("spawn", "maininst", "UpdateWorld_SpawnNPCs", [])
        if args.mode != "scout":
            clock(s, prefix + ".clock")
            snapshot(s, prefix + ".player", player_reg, PLAYER)
            player_reg(s)
            s.callm2(prefix + ".dungeon", "reg", "get_ZoneDungeon", [], ret="bool")
        s.swap("UpdateNPCs")
        if args.mode != "scout":
            rng_capture(s, prefix + ".phaseBefore.")
        s.callm("npc", "maininst", "UpdateWorld_NPCs", [])
        if args.mode != "scout":
            rng_capture(s, prefix + ".phaseAfter.")
        s.swap("UpdateProjectiles")
        s.callm("projectiles", "maininst", "UpdateWorld_Projectiles", [])
        s.swap("UpdateTime")
        s.callm("time", "maininst", "UpdateWorld_Time", [])
        scan(s, prefix)
    return s


def spawn_events(log, natural):
    lines = iter(log.splitlines())
    tick = 0
    pending = None
    spawns, attempts, births = {}, Counter(), {}
    birth = None
    for line in lines:
        if line == ("-440000" if natural else "-420100"):
            assert pending is None and birth is None
            tick += 1
        elif line == "-440001":
            offset, result = (int(next(lines)) for _ in range(2))
            attempts[f"IL_{offset:04x}={result}"] += 1
        elif line == "-440002":
            assert pending is None
            pending = [int(next(lines)) for _ in range(4)]
        elif line == "-440003":
            assert pending is not None
            slot = int(next(lines))
            spawns.setdefault(tick, []).append(dict(x=pending[0], y=pending[1], netId=pending[2], slot=slot))
            pending = None
        elif line == "-440004":
            assert birth is None
            birth = int(next(lines)), int(next(lines))
        elif line == "-440005":
            assert birth is not None
            slot = int(next(lines))
            births.setdefault(tick, []).append(dict(x=birth[0], y=birth[1], slot=slot))
            birth = None
    return spawns, dict(attempts), births


def prune(run):
    """Drop the private executable copies of a scout run; only its readback is kept."""
    import shutil
    for name in ("host", "osx", "home", "tmp", "save", "compiler-home"):
        target = run / name
        if target.exists() and not target.is_symlink() and target.parent == run:
            shutil.rmtree(target)
    for name in ("instrumented-server.exe", "Mono.Cecil.dll", "Patch.dll", "commands.bin", "trace.txt", "dungeon.wld"):
        target = run / name
        if target.is_file() and not target.is_symlink():
            target.unlink()


def capture(run, args):
    world, header = world_copy(run)
    world_hash = sha(world)
    host = make_host(run)
    add_instrumentation(run, host)
    x, y = args.player
    box = (x - 155, y - 107, x + 155, y + 135)
    s = build(world, args, box)
    binary, log = native_process(host, run, s.end())
    assert sha(world) == world_hash
    flat = {k: v["ret"] if isinstance(v, dict) and "ret" in v else v for k, v in s.decode(binary)}
    natural = args.mode in ("natural", "scout")
    spawns, attempts, births = spawn_events(log, natural)
    can_contain = flat["canContain"]
    summary = dict(seed=42, playerTile=args.player, frames=args.frames,
                   zoneDungeon=flat["initialZoneDungeon"], dungeonTiles=flat["initialDungeonTiles"],
                   slimeCanContainItems=can_contain,
                   spawned={t: v for t, v in spawns.items()}, attempts=attempts)
    if args.mode == "scout":
        exclusive(run / "scout.json", json.dumps(summary).encode())
        prune(run)
        hits = [(t, e) for t, v in spawns.items() for e in v if e["netId"] == TYPE]
        print("scout", args.player, "dungeon", summary["zoneDungeon"], summary["dungeonTiles"],
              "births", sum(len(v) for v in spawns.values()),
              "types", sorted(Counter(e["netId"] for v in spawns.values() for e in v).items()),
              "slime", hits[:3])
        return
    ticks = parse_log(log)
    assert len(ticks) == args.frames

    def table(label):
        return [flat[f"{label}.rng{i}"] for i in range(56)]

    rows, first = [], {}
    local_rng = table("initial")
    index = 0
    for tick, records in enumerate(ticks, 1):
        prefix = str(tick)
        before = table(prefix + ".phaseBefore")
        after = table(prefix + ".phaseAfter")
        assert local_rng == before
        draws, next_index = draws_between(index, before, after)
        assert draws is not None, tick
        if records or spawns.get(tick):
            rows.append(dict(tick=tick, clock=object_at(flat, prefix + ".clock", CLOCK),
                             player=object_at(flat, prefix + ".player", PLAYER),
                             zoneDungeon=flat[prefix + ".dungeon"], npcs=records, spawns=spawns.get(tick, []),
                             phaseBefore=dict(index=index, table=before),
                             phaseAfter=dict(index=next_index, table=after), phaseDraws=draws))
            for record in records:
                n = record["before"]
                first.setdefault((n["whoAmI"], n["netID"]), tick)
        local_rng, index = after, next_index

    tiles = [[x, y, c["type"], c["half"], c["inActive"], c["slope"], c["liquid"], c["liquidType"],
              c["frameX"], c["frameY"], c["active"], c["wall"], c["color"]]
             for (x, y), c in cells2(flat["tiles"], *box).items()
             if c["active"] or c["wall"] or c["liquid"]]
    geometry = dict(box=box, tiles=tiles, width=header["maxTilesX"], height=header["maxTilesY"],
                    surface=header["worldSurface"], rock=header["rockLayer"],
                    tileSolid=flat["tileSolid"], tileSolidTop=flat["tileSolidTop"], platforms=flat["platforms"])
    report = dict(scenario=args.mode, arena=args.arena, seed=42, playerTile=args.player, worldSha256=world_hash,
                  fullFrames=args.frames, initialZoneDungeon=flat["initialZoneDungeon"],
                  initialDungeonTiles=flat["initialDungeonTiles"], slimeCanContainItems=can_contain,
                  spawnAttempts=attempts, spawned=spawns, births=births, away=args.away, rows=rows, geometry=geometry)
    if args.mode in ("controlled", "arena"):
        report["scripted"] = dict(x=args.anchor[0] * 16 + 8, y=args.anchor[1] * 16, slot=flat["birth"])
        assert flat["birth"] == BIRTH_SLOT, flat["birth"]
        if True:
            report["birth"] = object_at(flat, "birthState", BIRTH_FIELDS)
    exclusive(run / "native.json", json.dumps(report, separators=(",", ":")).encode())
    print("dungeon", report["initialZoneDungeon"], report["initialDungeonTiles"],
          "tracked", sum(len(r["npcs"]) for r in rows), "first", first,
          "births", sum(len(v) for v in spawns.values()), "slime births", births)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=["scout", "natural", "controlled", "arena"])
    p.add_argument("--player", nargs=2, type=int, default=(3499, 543))
    p.add_argument("--anchor", nargs=2, type=int, default=(3497, 543))
    p.add_argument("--arena", choices=sorted(ARENAS), default=None)
    p.add_argument("--away", nargs=3, type=int, default=None, metavar=("FRAME", "X", "Y"))
    p.add_argument("--frames", type=int, default=950)
    args = p.parse_args()
    if args.frames < 1:
        p.error("--frames must be positive")
    with private_run(f"{args.mode}-{args.arena + '-' if args.arena else ''}{args.player[0]}-{args.player[1]}") as (run, _):
        print("capturing", run, flush=True)
        capture(run, args)
