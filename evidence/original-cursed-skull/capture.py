"""Capture Cursed Skulls and Water Spheres from an original Classic dungeon."""
import argparse
from collections import Counter
import json
from pathlib import Path
import struct
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from base_probe import PLAYER, add_instrumentation, load_world, make_host, object_at, parse_log
from capture_opening import CLOCK, GUC0, MARK_MAX, MARK_RANGE, SEED42_SHA, WHO, bstr, clock, draws_between, parse_world, player_reg, rng_capture, scan, snapshot
from forestlib import cells2
from meleelib import npc_reg, spawn_npc
from safeio import WORLD, exclusive, native_process, private_run, regular, sha

BIRTHS = (34,)
BIRTH_FIELDS = {
    "active": "bool", "type": "i32", "netID": "i32", "aiStyle": "i32", "direction": "i32",
    "directionY": "i32", "spriteDirection": "i32", "target": "i32", "oldTarget": "i32",
    "timeLeft": "i32", "position": "vec2", "width": "i32", "height": "i32",
    "noGravity": "bool", "noTileCollide": "bool", "life": "i32", "lifeMax": "i32",
    "damage": "i32", "defDamage": "i32", "defense": "i32", "defDefense": "i32",
    "scale": "f32", "value": "f32", "knockBackResist": "f32", "alpha": "i32",
    "npcSlots": "f32", "netUpdate": "bool",
}


def world_copy(run, seed):
    original = regular(WORLD).read_bytes()
    assert sha(WORLD) == SEED42_SHA
    fmt, h, offsets = parse_world(original)
    assert fmt["version"] == 326 and h["seedText"] == "42" and h["gameMode"] == 0
    assert 10 <= seed < 100 and not h["hardMode"] and not h["downedBoss3"]
    data = bytearray(original)
    start = offsets["seedText"]
    data[start + 1:start + 3] = str(seed).encode()
    data[offsets["downedBoss3"]] = 1
    assert parse_world(data)[1] == dict(h, seedText=str(seed), downedBoss3=True)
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
    if args.mode == "controlled":
        bx, by = args.anchor
        s.swap("probeSpawn")
        for slot, net_id in enumerate(BIRTHS, 2):
            spawn_npc(s, f"birth-{net_id}", bx * 16 + 8, by * 16, net_id)
            snapshot(s, str(net_id), lambda s: npc_reg(s, slot), BIRTH_FIELDS)
    s.dump2("tiles", *box)
    s.dump_arr("tileSolid", "Terraria.Main", "tileSolid", "bool")
    s.dump_arr("tileSolidTop", "Terraria.Main", "tileSolidTop", "bool")
    s.dump_arr("platforms", "Terraria.ID.TileID+Sets", "Platforms", "bool")
    s.swap("UpdateNPCs")
    rng_capture(s, "initial.")
    for frame in range(1, args.frames + 1):
        prefix = str(frame)
        if args.dead_at and frame == args.dead_at:
            s.setf("player", "dead", "bool", True)
        if args.retreat_at and frame >= args.retreat_at:
            s.setf("player", "position", "vec2",
                   (x * 16 - 2 + args.retreat_distance + args.retreat_speed * (frame - args.retreat_at),
                    y * 16 - 42))
        s.callstatic("Terraria.NPC", "UpdateProtectedSpawnSlots")
        s.b += (bytes([84]) + bstr("Terraria.Main, TerrariaServer") + bstr("_gameUpdateCount")
                + struct.pack("<I", GUC0 + frame))
        if args.mode == "natural":
            # A stationary fixture stages the target without simulating the local
            # client death and respawn camera. The native spawn phase is intact.
            s.swap("SpawnNPCs")
            s.callm("spawn", "maininst", "UpdateWorld_SpawnNPCs", [])
        clock(s, prefix + ".clock")
        snapshot(s, prefix + ".player", player_reg, PLAYER)
        player_reg(s)
        s.callm2(prefix + ".dungeon", "reg", "get_ZoneDungeon", [], ret="bool")
        s.swap("UpdateNPCs")
        rng_capture(s, prefix + ".phaseBefore.")
        s.callm("npc", "maininst", "UpdateWorld_NPCs", [])
        rng_capture(s, prefix + ".phaseAfter.")
        if args.mode == "natural":
            s.swap("UpdateProjectiles")
            s.callm("projectiles", "maininst", "UpdateWorld_Projectiles", [])
            s.swap("UpdateTime")
            s.callm("time", "maininst", "UpdateWorld_Time", [])
            scan(s, prefix)
    return s


def capture(run, args):
    world, header = world_copy(run, args.seed)
    world_hash = sha(world)
    host = make_host(run)
    add_instrumentation(run, host)
    x, y = args.player
    box = (x - 155, y - 107, x + 155, y + 135)
    s = build(world, args, box)
    binary, log = native_process(host, run, s.end())
    assert sha(world) == world_hash
    flat = {k: v["ret"] if isinstance(v, dict) and "ret" in v else v for k, v in s.decode(binary)}
    ticks = parse_log(log)
    assert len(ticks) == args.frames
    spawns, attempts, spheres = spawn_events(log, args.mode == "natural")
    spawn_rolls, spawn_states = spawn_random_draws(log)
    if args.mode == "controlled":
        births = []
        for net_id in BIRTHS:
            fields = object_at(flat, str(net_id), BIRTH_FIELDS)
            assert fields["netID"] == net_id, (flat[f"birth-{net_id}"], fields)
            births.append(dict(slot=flat[f"birth-{net_id}"], x=args.anchor[0] * 16 + 8,
                               y=args.anchor[1] * 16, **fields))
        exclusive(run / "births.json", (json.dumps(births, indent=2) + "\n").encode())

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
        if records:
            row = dict(tick=tick, clock=object_at(flat, prefix + ".clock", CLOCK),
                             player=object_at(flat, prefix + ".player", PLAYER),
                             zoneDungeon=flat[prefix + ".dungeon"], npcs=records, spawns=spawns.get(tick, []),
                             spheres=spheres.get(tick, []), phaseBefore=dict(index=index, table=before),
                             phaseAfter=dict(index=next_index, table=after), phaseDraws=draws)
            if args.mode == "natural":
                row["spawnBefore"] = spawn_states[tick]["before"]
                row["spawnAfter"] = spawn_states[tick]["after"]
                row["spawnDraws"] = spawn_rolls.get(tick, [])
            rows.append(row)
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
    report = dict(scenario=args.mode, seed=args.seed, playerTile=args.player, worldSha256=world_hash,
                  fullFrames=args.frames, initialZoneDungeon=flat["initialZoneDungeon"],
                  initialDungeonTiles=flat["initialDungeonTiles"], spawnAttempts=attempts,
                  spawned=spawns, rows=rows, geometry=geometry)
    report["deadAt"] = args.dead_at
    report["retreat"] = dict(at=args.retreat_at, distance=args.retreat_distance, speed=args.retreat_speed)
    if args.mode == "natural":
        report["spawnPhases"] = [dict(tick=tick, **spawn_states[tick], draws=spawn_rolls.get(tick, []))
                                 for tick in range(1, args.frames + 1)]
    exclusive(run / "native.json", json.dumps(report, separators=(",", ":")).encode())
    print("dungeon", report["initialZoneDungeon"], report["initialDungeonTiles"],
          "tracked", sum(len(r["npcs"]) for r in rows), "first", first,
          "attempts", attempts, "births", sum(len(v) for v in spawns.values()))


def spawn_events(log, natural):
    lines = iter(log.splitlines())
    tick = 0
    pending = None
    spawns, attempts, spheres = {}, Counter(), {}
    sphere = None
    for line in lines:
        if line == ("-440000" if natural else "-420100"):
            assert pending is None and sphere is None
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
            assert sphere is None
            sphere = int(next(lines)), int(next(lines))
        elif line == "-440005":
            assert sphere is not None
            slot = int(next(lines))
            spheres.setdefault(tick, []).append(dict(x=sphere[0], y=sphere[1], slot=slot))
            sphere = None
    return spawns, dict(attempts), spheres


def spawn_random_draws(log):
    lines = iter(log.splitlines())
    tick, in_spawn, result, states = 0, False, {}, {}
    for line in lines:
        if line == "-440000":
            tick += 1
            in_spawn = True
        elif line == "-420100":
            in_spawn = False
        elif line in ("-440010", "-440011"):
            values = [int(next(lines)) for _ in range(57)]
            states.setdefault(tick, {})["before" if line == "-440010" else "after"] = dict(index=values[0], table=values[1:])
        elif in_spawn and line == str(MARK_MAX):
            result.setdefault(tick, []).append([0, int(next(lines)), int(next(lines))])
        elif in_spawn and line == str(MARK_RANGE):
            result.setdefault(tick, []).append([int(next(lines)), int(next(lines)), int(next(lines))])
    return result, states


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=["natural", "controlled"])
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--player", nargs=2, type=int, default=(3500, 543))
    p.add_argument("--anchor", nargs=2, type=int, default=(3499, 543))
    p.add_argument("--frames", type=int, default=950)
    p.add_argument("--dead-at", type=int, default=0)
    p.add_argument("--retreat-at", type=int, default=0)
    p.add_argument("--retreat-distance", type=int, default=2800)
    p.add_argument("--retreat-speed", type=int, default=6)
    args = p.parse_args()
    if args.frames < 1:
        p.error("--frames must be positive")
    with private_run(f"{args.mode}-{args.seed}") as (run, _):
        print("capturing", run, flush=True)
        capture(run, args)
