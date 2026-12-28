"""Run original single-player spawn phases with a continuous world-seeded RNG."""
from collections import Counter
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
    npc_reg, parse_world, player_reg, regf, regidx, regval, rng_capture,
    scan, sets, sf2reg, snapshot)
from safeio import ROOT, WORLD, checked, exclusive, native_process, private_run, regular, sha

SCENARIOS = {
    "full-moon": (42, 0, 753.0, 2200),
    "new-moon": (43, 4, 16000.0, 2200),
    "late-night": (49, 0, 27200.0, 2200),
    "early-night": (61, 4, 0.0, 2200),
}
SPAWN_FIELDS = dict(active="bool", type="i32", netID="i32", position="vec2", velocity="vec2",
                    width="i32", height="i32", life="i32", lifeMax="i32", aiStyle="i32",
                    damage="i32", defense="i32", target="i32", direction="i32", noTileCollide="bool")
TRACKED = 10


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


def frame_inputs(s, prefix):
    clock(s, prefix + ".clock")
    for name in ("fireFlyChance", "fireFlyMultiple", "goldCritterChance"):
        s.gets(f"{prefix}.{name}", "Terraria.NPC", name, "i32")
    s.callm2(prefix + ".tooWindy", "static", "get_TooWindyForButterflies", [], ret="bool",
             static_type="Terraria.NPC")
    snapshot(s, prefix + ".player", player_reg,
             dict(luck="f32", statLifeMax="i32", position="vec2", nearbyActiveNPCs="f32"))


def frame_after(s, prefix):
    rng_capture(s, prefix + ".spawn.")
    for slot in range(TRACKED):
        actor = f"{prefix}.slot{slot}"
        snapshot(s, actor, lambda stream: npc_reg(stream, slot), SPAWN_FIELDS)
        for i in range(4):
            npc_reg(s, slot)
            regf(s, "ai")
            regidx(s, i)
            regval(s, f"{actor}.ai{i}", "f32")


def build(world, frames):
    s = load_world(world)
    s.swap("SpawnNPC")
    rng_capture(s, "initial.")
    for frame in range(1, frames + 1):
        prefix = str(frame)
        s.callstatic("Terraria.NPC", "UpdateProtectedSpawnSlots")
        s.b += (bytes([84]) + bstr("Terraria.Main, TerrariaServer") + bstr("_gameUpdateCount")
                + struct.pack("<I", GUC0 + frame))
        s.swap("UpdatePlayers")
        s.calli("Update", WHO)
        frame_inputs(s, prefix)
        # The real spawn wrapper switches (and restores) the independent SpawnNPC stream itself.
        s.swap("SpawnNPCs")
        s.callm("spawn", "maininst", "UpdateWorld_SpawnNPCs", [])
        s.swap("SpawnNPC")
        frame_after(s, prefix)
        s.swap("UpdateNPCs")
        s.callm("npc", "maininst", "UpdateWorld_NPCs", [])
        s.swap("UpdateProjectiles")
        s.callm("projectiles", "maininst", "UpdateWorld_Projectiles", [])
        s.swap("UpdateTime")
        s.callm("time", "maininst", "UpdateWorld_Time", [])
        scan(s, prefix)
    return s


def parse_log(log):
    lines = log.splitlines()

    def nums(at, count):
        return list(map(int, lines[at + 1:at + 1 + count]))

    def state(at):
        data = nums(at, 57)
        return {"index": data[0], "table": data[1:]}

    rows = []
    active = None
    for i, line in enumerate(lines):
        if line == "-410000":
            assert active is None
            active = dict(rolls=[], births=[])
        elif line == "-410001":
            assert active is not None
            rows.append(active)
            active = None
        elif active is None:
            continue
        elif line == str(MARK_MAX):
            limit, result = nums(i, 2)
            active["rolls"].append([0, limit, result])
        elif line == str(MARK_RANGE):
            active["rolls"].append(nums(i, 3))
        elif line == "-410005":
            active["attemptReturn"] = nums(i, 2)
        elif line == "-410010":
            fields = ("x", "y", "tileType", "wallType", "inSafeX", "player", "startingHealth", "numberPlayers",
                      "waterTile", "surface", "raining", "graveyard", "luckIntegral")
            active["inputs"] = dict(zip(fields, nums(i, len(fields))))
            active["entry"] = state(i + len(fields))
            active["entryRollIndex"] = len(active["rolls"])
        elif line == "-410011":
            active["settings"] = nums(i, 4)
            active["afterSettings"] = state(i + 4)
        elif line == "-410020":
            active["leaf"] = state(i)
            active["leafRollIndex"] = len(active["rolls"])
        elif line == "-410030":
            active["selectedReturn"], = nums(i, 1)
            active["afterChoice"] = state(i + 1)
            active["returnRollIndex"] = len(active["rolls"])
        elif line == "-410040":
            active["births"].append(dict(args=nums(i, 4), before=state(i + 4)))
        elif line == "-410050":
            active["births"][-1].update(slot=nums(i, 1)[0], after=state(i + 1))
    assert active is None
    return rows


def decode_rows(s, binary, log, rng_inputs=None):
    flat = {k: v["ret"] if isinstance(v, dict) and "ret" in v else v for k, v in s.decode(binary)}
    rows = parse_log(log)

    def table(label):
        return [flat[f"{label}.rng{i}"] for i in range(56)]

    before, cursor = (table("initial"), 0) if rng_inputs is None else (None, 0)
    finished = []
    for tick, row in enumerate(rows, 1):
        prefix = str(tick)
        after = table(prefix + ".spawn")
        if rng_inputs is not None:
            before, cursor = table(prefix + ".initial"), 0
            row["attemptSeed"] = rng_inputs[tick - 1]
        count, index = draws_between(cursor, before, after)
        assert count is not None, tick
        phases = dict(before={"index": cursor, "table": before}, after={"index": index, "table": after}, samples=count)
        before, cursor = after, index
        for birth in row["births"]:
            slot = birth["slot"]
            if slot < TRACKED:
                actor = f"{prefix}.slot{slot}"
                spawn = object_at(flat, actor, SPAWN_FIELDS)
                spawn["ai"] = [flat[f"{actor}.ai{i}"] for i in range(4)]
                birth["created"] = spawn
        row.update(tick=tick, clock=object_at(flat, prefix + ".clock", CLOCK),
                   player=object_at(flat, prefix + ".player", ("statLifeMax", "position", "luck", "nearbyActiveNPCs")),
                   fireFlyChance=flat[prefix + ".fireFlyChance"], fireFlyMultiple=flat[prefix + ".fireFlyMultiple"],
                   goldCritterChance=flat[prefix + ".goldCritterChance"], tooWindy=flat[prefix + ".tooWindy"],
                   phase=phases)
        finished.append(row)
    return finished


def capture(run, mode, frames):
    seed, moon, time, _ = SCENARIOS[mode]
    world, world_sha = prepare_world(run, seed, moon, time)
    private = make_host(run)
    add_instrumentation(run, private)
    s = build(world, frames)
    binary, log = native_process(private, run, s.end())
    assert sha(world) == world_sha
    rows = decode_rows(s, binary, log)
    assert len(rows) == frames, (len(rows), frames)
    assert rows[0]["clock"]["time"] == time and rows[0]["clock"]["moonPhase"] == moon
    report = dict(scenario=mode, seed=seed, moon=moon, time=time, loadSeed=LOAD_SEED, worldSha256=world_sha,
                  frames=rows)
    exclusive(run / "native.json", json.dumps(report, separators=(",", ":")).encode())
    leaves = [r for r in rows if "leaf" in r]
    print("run", run)
    print("ordinary night selections", len(leaves), "types",
          dict(Counter(b["args"][2] for r in leaves for b in r["births"])))
    print("all births", [(r["tick"], [b["args"][2:] for b in r["births"]]) for r in rows if r["births"]])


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
