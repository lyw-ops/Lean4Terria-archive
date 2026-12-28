"""Capture original complete NPC updates in natural and controlled night fixtures."""
from pathlib import Path
import argparse
import json
import struct
import subprocess
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from capture_opening import (CStream, CLOCK, GUC0, LOAD_SEED, MARK_MAX, MARK_RANGE,
    RESOURCES, SEED42_SHA, WHO, bstr, client_init, clock, draws_between, make_host,
    parse_world, player_reg, rng_capture, scan, sets, snapshot)
from forestlib import cells2
from meleelib import spawn_npc
from safeio import ROOT, WORLD, checked, exclusive, native_process, private_run, regular, sha

SCENARIOS = {
    "full-moon": (42, 0, 753.0, 920),
    "new-moon": (43, 4, 16000.0, 340),
    "early-night": (61, 4, 0.0, 990),
    "zombie-wall": (42, 0, 1000.0, 160),
    "zombie-slope": (42, 0, 1000.0, 155),
    "eye-wall": (42, 0, 1000.0, 160),
    "eye-despawn": (42, 0, 1000.0, 8),
    "zombie-despawn": (42, 0, 1000.0, 8),
}
CONTROLLED = ("zombie-wall", "zombie-slope", "eye-wall", "eye-despawn", "zombie-despawn")
FIELDS = ("whoAmI", "type", "netID", "aiStyle", "active", "width", "height", "target", "oldTarget",
          "direction", "directionY", "oldDirection", "oldDirectionY", "spriteDirection", "life", "lifeMax",
          "damage", "defDamage", "defense", "timeLeft", "collideX", "collideY", "noTileCollide", "noGravity",
          "wet", "justHit", "netUpdate", "stairFall", "soundDelay", "aiAction", "despawnEncouraged",
          "scale", "rotation", "stepSpeed", "gfxOffY", "npcSlots")
VECTORS = ("position", "velocity", "oldPosition", "oldVelocity")
RECTS = ("targetRect", "frame")
PLAYER = dict(active="bool", dead="bool", ghost="bool", position="vec2", width="i32", height="i32",
              aggro="i32", itemAnimation="i32")
BOX = (1950, 207, 2270, 435)
GROUPS = { -420000: "before", -420001: "after", -420010: "beforeAI", -420011: "afterAI",
           -420030: "beforeCollision", -420031: "afterCollision" }


def object_at(flat, prefix, fields):
    return {name: flat[f'{prefix}.{name}'] for name in fields}


def add_instrumentation(run, host, direct=False):
    sky = ROOT.parent / "original-forest-sky"
    installed = Path.home() / "Library/Application Support/Steam/steamapps/common"
    dotnet = regular(installed / "tModLoader/dotnet/dotnet")
    runtime = installed / "tModLoader/dotnet/shared/Microsoft.NETCore.App/8.0.0"
    compiler = regular(sky / "toolchain/tasks/netcore/bincore/csc.dll")
    cecil = run / "Mono.Cecil.dll"
    exclusive(cecil, regular(sky / "compiler/Mono.Cecil.dll").read_bytes())
    runtimeconfig = regular(sky / "runtime/Probe.runtimeconfig.json").read_bytes()
    exclusive(run / "Patch.runtimeconfig.json", runtimeconfig)
    home = run / "compiler-home"
    home.mkdir()
    profile = run / "compiler.sb"
    location = json.dumps(str(run), ensure_ascii=False)
    exclusive(profile, (f'(version 1)\n(allow default)\n(deny file-write*)\n'
                        f'(allow file-write* (subpath {location}) (literal "/dev/null"))\n').encode())
    env = {"PATH": "/usr/bin:/bin", "HOME": str(home), "TMPDIR": str(home), "DOTNET_CLI_HOME": str(home),
           "DOTNET_CLI_TELEMETRY_OPTOUT": "1", "DOTNET_EnableDiagnostics": "0"}

    def call(*args):
        subprocess.run(["/usr/bin/sandbox-exec", "-f", str(profile), str(dotnet), *map(str, args)],
                       cwd=run, env=env, check=True, timeout=120, stdin=subprocess.DEVNULL)

    patch = run / "Patch.dll"
    call(compiler, "-nologo", "-noconfig", "-nostdlib", "-target:exe", f"-out:{patch}", f"-r:{cecil}",
         *(f"-r:{p}" for p in sorted(checked(runtime).glob("*.dll"))), regular(ROOT / "Patch.cs"))
    target = host / RESOURCES / "TerrariaServer.exe"
    incoming = run / "instrumented-server.exe"
    call(regular(patch), regular(target), incoming, "direct" if direct else "continuous")
    regular(incoming).replace(target)


def prepare_world(run, seed, moon, time):
    original = regular(WORLD).read_bytes()
    assert sha(WORLD) == SEED42_SHA
    fmt, header, offsets = parse_world(original)
    assert fmt["version"] == 326 and header["seedText"] == "42" and header["gameMode"] == 0
    data = bytearray(original)
    seed_offset = offsets["seedText"]
    assert data[seed_offset:seed_offset + 3] == b"\x0242" and 10 <= seed < 100
    data[seed_offset + 1:seed_offset + 3] = str(seed).encode()
    time_offset = offsets["time"]
    assert offsets["dayTime"] == time_offset + 8 and offsets["moonPhase"] == time_offset + 9
    struct.pack_into("<dBi", data, time_offset, time, 0, moon)
    expected = dict(header, seedText=str(seed), time=time, dayTime=False, moonPhase=moon)
    assert parse_world(data)[1] == expected
    world = run / "night.wld"
    exclusive(world, data)
    return world, sha(world)


def load_world(world):
    s = CStream()
    s.info()
    s.setf("Main", "dedServ", "bool", True)
    s.new_main()
    s.callstatic("Terraria.Lang", "InitializeLegacyLocalization")
    s.callmain("Initialize")
    for name, value in (("cycles", 7), ("curMaxLiquid", 25000)):
        sets(s, "Terraria.Liquid", name, "i32", value)
    s.seed(LOAD_SEED)
    s.set_world(str(world))
    s.callstatic("Terraria.WorldGen", "serverLoadWorldCallBack")
    s.setf("Main", "netMode", "i32", 0)
    client_init(s)
    s.new_player()
    s.register(WHO)
    s.setf("player", "active", "bool", True)
    s.spawn(1)
    s.setf("Main", "myPlayer", "i32", WHO)
    scan(s, "start")
    player_reg(s)
    s.callm2("initBiomes", "reg", "UpdateBiomes", [])
    return s


def controlled_scene(s, mode):
    for x in range(2055, 2146):
        for y in range(222, 264):
            s.tile(dict(x=x, y=y, type=0, active=False))
        s.tile(dict(x=x, y=260, type=1))
    if mode == "zombie-wall":
        for y in range(258, 260):
            s.tile(dict(x=2086, y=y, type=1))
    elif mode == "zombie-slope":
        s.tile(dict(x=2086, y=259, type=1, slope=2))
        for x in range(2087, 2110):
            s.tile(dict(x=x, y=259, type=1))
    elif mode == "eye-wall":
        for y in range(228, 260):
            s.tile(dict(x=2090, y=y, type=1))
    position = (2110 * 16, 258 * 16 - 42)
    if mode.endswith("despawn"):
        position = (2450 * 16, 259 * 16 - 42)
    s.setf("player", "position", "vec2", position)
    s.swap("probeSpawn")
    is_eye = mode.startswith("eye-")
    spawn = (2080 * 16 + 8, 248 * 16 if is_eye else 260 * 16)
    spawn_npc(s, "controlled.slot", *spawn, 2 if is_eye else 3)


def build(world, mode, frames):
    s = load_world(world)
    controlled = mode in CONTROLLED
    if controlled:
        controlled_scene(s, mode)
    s.dump2("tiles", *BOX)
    s.dump_arr("tileSolid", "Terraria.Main", "tileSolid", "bool")
    s.dump_arr("tileSolidTop", "Terraria.Main", "tileSolidTop", "bool")
    s.dump_arr("platforms", "Terraria.ID.TileID+Sets", "Platforms", "bool")
    s.swap("UpdateNPCs")
    rng_capture(s, "initial.")
    for frame in range(1, frames + 1):
        prefix = str(frame)
        s.callstatic("Terraria.NPC", "UpdateProtectedSpawnSlots")
        s.b += (bytes([84]) + bstr("Terraria.Main, TerrariaServer") + bstr("_gameUpdateCount")
                + struct.pack("<I", GUC0 + frame))
        if not controlled:
            s.swap("UpdatePlayers")
            s.calli("Update", WHO)
            s.swap("SpawnNPCs")
            s.callm("spawn", "maininst", "UpdateWorld_SpawnNPCs", [])
        clock(s, prefix + ".clock")
        snapshot(s, prefix + ".player", player_reg, PLAYER)
        s.swap("UpdateNPCs")
        rng_capture(s, prefix + ".phaseBefore.")
        s.callm("npc", "maininst", "UpdateWorld_NPCs", [])
        rng_capture(s, prefix + ".phaseAfter.")
        if not controlled:
            s.swap("UpdateProjectiles")
            s.callm("projectiles", "maininst", "UpdateWorld_Projectiles", [])
            s.swap("UpdateTime")
            s.callm("time", "maininst", "UpdateWorld_Time", [])
            scan(s, prefix)
    return s


def parse_log(log):
    lines = log.splitlines()
    ticks = []
    update = None
    i = 0

    def nums(n):
        nonlocal i
        start = i
        i += n
        return list(map(int, lines[start:i]))

    def state():
        item = dict(zip(FIELDS, nums(len(FIELDS))))
        for k in VECTORS + ("ai", "localAI"):
            item[k] = [n & 0xffffffff for n in nums(2 if k in VECTORS else 4)]
        for field in RECTS:
            item[field] = nums(4)
        for field in ("scale", "rotation", "stepSpeed", "gfxOffY", "npcSlots"):
            item[field] &= 0xffffffff
        item["frameCounter"] = nums(1)[0] & 0xffffffff
        index, *table = nums(57)
        return item, {"index": index, "table": table}

    while i < len(lines):
        line = lines[i]
        i += 1
        if line == "-420100":
            assert update is None
            ticks.append([])
        elif line in tuple(map(str, GROUPS)):
            name = GROUPS[int(line)]
            if name == "before":
                assert update is None
                update = {"blocks": [], "rolls": []}
            assert update is not None, (name, len(ticks))
            update[name], update[name + "Rng"] = state()
            if name == "after":
                ticks[-1].append(update)
                update = None
        elif update is not None and line == "-420020":
            update["blocks"].extend(nums(1))
        elif update is not None and line == str(MARK_MAX):
            bound, value = nums(2)
            update["rolls"].append([0, bound, value])
        elif update is not None and line == str(MARK_RANGE):
            update["rolls"].append(nums(3))
    assert update is None
    return ticks


def capture(run, mode, frames):
    seed, moon, time, _ = SCENARIOS[mode]
    world, world_sha = prepare_world(run, seed, moon, time)
    private = make_host(run)
    add_instrumentation(run, private)
    s = build(world, mode, frames)
    binary, log = native_process(private, run, s.end())
    assert sha(world) == world_sha
    flat = {k: v["ret"] if isinstance(v, dict) and "ret" in v else v for k, v in s.decode(binary)}
    ticks = parse_log(log)
    assert len(ticks) == frames, (len(ticks), frames)

    def table(label):
        return [flat[f"{label}.rng{i}"] for i in range(56)]

    all_rows = []
    local_rng = table("initial")
    index = 0
    for tick, rows in enumerate(ticks, 1):
        prefix = str(tick)
        before = table(prefix + ".phaseBefore")
        after = table(prefix + ".phaseAfter")
        assert local_rng == before
        n, next_index = draws_between(index, before, after)
        assert n is not None, tick
        if rows:
            all_rows.append(dict(tick=tick, clock=object_at(flat, prefix + ".clock", CLOCK),
                                 player=object_at(flat, prefix + ".player", PLAYER), npcs=rows,
                                 phaseBefore={"index": index, "table": before},
                                 phaseAfter={"index": next_index, "table": after}, phaseDraws=n))
        local_rng = after
        index = next_index

    header = parse_world(world.read_bytes())[1]
    tiles = [[x, y, c["type"], c["half"], c["inActive"], c["slope"], c["liquid"], c["liquidType"],
              c["frameX"], c["frameY"], c["active"], c["wall"], c["color"]]
             for (x, y), c in cells2(flat["tiles"], *BOX).items()
             if c["active"] or c["wall"] or c["liquid"]]
    geo = dict(box=BOX, tiles=tiles, width=header["maxTilesX"], height=header["maxTilesY"],
               surface=header["worldSurface"], rock=header["rockLayer"],
               tileSolid=flat["tileSolid"], tileSolidTop=flat["tileSolidTop"], platforms=flat["platforms"])
    report = dict(scenario=mode, seed=seed, moon=moon, time=time, worldSha256=world_sha, fullFrames=frames,
                  rows=all_rows, geometry=geo)
    exclusive(run / "native.json", json.dumps(report, separators=(",", ":")).encode())
    print("run", run, "tracked actor frames", sum(len(r["npcs"]) for r in all_rows))
    first = {}
    for row in all_rows:
        for record in row["npcs"]:
            n = record["before"]
            first.setdefault((n["whoAmI"], n["netID"]), row["tick"])
    print("first seen", first)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scenario", choices=SCENARIOS)
    parser.add_argument("--frames", type=int)
    opts = parser.parse_args()
    frames = opts.frames if opts.frames is not None else SCENARIOS[opts.scenario][3]
    if frames < 1:
        parser.error("--frames must be positive")
    with private_run(opts.scenario) as (run, _):
        print("capturing", run, flush=True)
        capture(run, opts.scenario, frames)
