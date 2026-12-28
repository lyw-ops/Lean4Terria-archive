#!/usr/bin/env python3
"""Capture the original 1.4.5.8 morning ambience and the surrounding outer weather."""
import argparse
import json
from pathlib import Path
import shutil
import struct
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT.parent / "original-forest-clock"), str(ROOT.parent / "original-forest-clock/load")]
from capture_clock import (
    PROBE, RESOURCES, OSX, WHO, GUC0, LOAD_SEED, Assembly, T_METHOD, T_TYPEREF,
    CStream, capture_rng, current_clock, current_critters, find_method, run_host, client_init,
    npc_reg, player_reg, regf, regval, sf2reg, bstr,
)
from capture_extended import snapshot, resident
from capture_weather import WEATHER_FIELDS

RESET = -310001
FAST = -310002
PACKET = -310003
OUTER = "ProbeOuterAmbience"


def instrument():
    source = PROBE / "host"
    private = ROOT / "host"
    if not private.exists():
        shutil.copytree(source, private, symlinks=True)
    asm = Assembly(source / RESOURCES / "TerrariaServer.exe")
    target = private / RESOURCES / "TerrariaServer.exe"
    if target.is_symlink():
        target.unlink()
    data = bytearray(asm.d)
    pe, = struct.unpack_from("<I", data, 60)
    count, = struct.unpack_from("<H", data, pe + 6)
    section = pe + 24 + struct.unpack_from("<H", data, pe + 20)[0] + 40 * (count - 1)
    assert data[section:section+6] == b".reloc"
    _, rva_base, size, raw = struct.unpack_from("<IIII", data, section + 8)
    va, fa = struct.unpack_from("<II", data, pe + 24 + 32)
    assert len(data) == raw + size

    def field(name):
        result, = [0x04000000 + i for i in range(1, asm.rows[4]+1) if asm.token(0x04000000+i) == name]
        return result

    output = 0x0A0006CC
    assert asm.token(output) == "System.Console::WriteLine(object)"
    i32, = (0x01000000 | i for i in range(1, asm.rows[T_TYPEREF] + 1)
            if asm.typeref_name(i) == "System.Int32")

    def op(code, operand):
        return bytes([code]) + struct.pack("<I", operand & 0xffffffff)

    def wr(expr):
        return expr + op(0x8C, i32) + op(0x28, output)

    def relocate(owner, name, transform):
        _, _, method, rva = find_method(asm, owner, name)[0]
        address = asm.off(rva)
        if data[address] & 3 == 2:
            length, depth, local_sig, offset, flags = data[address] >> 2, 8, 0, 1, 0x3003
        else:
            flags, depth, length, local_sig = struct.unpack_from("<HHII", data, address)
            assert flags in (0x3003, 0x3013), (name, flags)
            offset = 12
        code = transform(bytes(data[address+offset:address+offset+length]))
        start = (len(data) - raw + 3) & ~3
        data.extend(bytes(raw + start - len(data)))
        data.extend(struct.pack("<HHII", flags, max(depth, 3), len(code), local_sig) + code)
        row = asm.tbl_off[T_METHOD] + (method - 1) * sum(asm.schema[T_METHOD])
        struct.pack_into("<I", data, row, rva_base + start)

    def observe_hash(code):
        assert code[0x13] == 0x6A and code[-1] == 0x2A
        return code[:0x13] + wr(op(0x20, FAST)) + wr(b"\x25") + code[0x13:]

    def observe_spawn(code):
        assert code[10] == 0x0A and code[-1] == 0x2A
        telemetry = (wr(op(0x20, PACKET)) + wr(op(0x7E, field("Terraria.Main::_gameUpdateCount")))
                     + wr(b"\x02" + op(0x7B, field("Terraria.Entity::whoAmI")))
                     + wr(b"\x03") + wr(b"\x06"))
        return code[:11] + telemetry + code[11:]

    relocate("Terraria.Main", "ResetWindCounter", lambda code: wr(op(0x20, RESET)) + wr(b"\x02") + code)
    relocate("Terraria.Utilities.FastRandom", "CreateWithRandomSeed", observe_hash)
    relocate("Terraria.GameContent.NetModules.NetAmbienceModule", "SerializeSkyEntitySpawn", observe_spawn)
    size = len(data) - raw
    padded = (size + fa - 1) // fa * fa
    data.extend(bytes(padded - size))
    struct.pack_into("<III", data, section + 8, size, rva_base, padded)
    struct.pack_into("<I", data, section + 36, 0x60000060)
    struct.pack_into("<I", data, pe + 24 + 56, (rva_base + size + va - 1) // va * va)
    target.write_bytes(data)
    return private


TERRARIA_MAIN = "Terraria.Main"
TERRARIA_AMBIENCE = "Terraria.GameContent.Ambience.AmbienceServer"
BASIC_ENV = {"time":"f64", "dayTime":"bool", "dayRate":"i32", "hardMode":"bool", "eclipse":"bool",
             "remixWorld":"bool", "raining":"bool", "cloudAlpha":"f32", "worldSurface":"f64",
             "windSpeedTarget":"f32", "tenthAnniversaryWorld":"bool"}
ZONES = ("ZoneDesert", "ZoneHallow", "ZoneBeach", "ZoneCorrupt", "ZoneCrimson", "ZoneJungle")
NPC_INFO = ("active", "type", "townNPC")


def ambience_reg(s):
    sf2reg(s, TERRARIA_MAIN, "AmbienceServer")


def countdown(s, tag):
    ambience_reg(s)
    regf(s, "_updatesUntilNextAttempt")
    regval(s, tag, "i32")


def snapshot_player(s, tag, with_zones=True):
    for member, fmt in (("active", "bool"), ("position", "vec2"), ("dead", "bool"), ("whoAmI", "i32")):
        player_reg(s); regf(s, member); regval(s, f"{tag}.{member}", fmt)
    if with_zones:
        for zone in ZONES:
            player_reg(s)
            s.callm2(f"{tag}.{zone}", "reg", "get_" + zone, [], ret="bool")


def before_frame(s, label):
    for field_name, kind in BASIC_ENV.items():
        s.gets(label + "." + field_name, TERRARIA_MAIN, field_name, kind)
    for getter in ("IsItRaining", "IsItAHappyWindyDay"):
        s.callm2(label + "." + getter, "static", "get_" + getter, [], ret="bool", static_type=TERRARIA_MAIN)
    s.gets(label + ".butterflyChance", "Terraria.NPC", "butterflyChance", "i32")
    s.callm2(label + ".TooWindyForButterflies", "static", "get_TooWindyForButterflies", [], ret="bool", static_type="Terraria.NPC")


def setup(s, world, seed):
    s.info()
    s.setf("Main", "dedServ", "bool", True)
    s.new_main()
    s.callstatic("Terraria.Lang", "InitializeLegacyLocalization")
    s.callmain("Initialize")
    s.seed(seed)
    s.set_world(str(world))
    s.callstatic("Terraria.IO.WorldFile", "LoadWorld")
    s.setf("Main", "netMode", "i32", 0)
    client_init(s)

    s.new_player()
    s.register(WHO)
    s.setf("player", "active", "bool", True)
    s.setf("Main", "gameMenu", "bool", False)
    capture_rng(s, "beforeRabbit")
    s.spawn(1)
    capture_rng(s, "afterRabbit")
    s.setf("Main", "myPlayer", "i32", WHO)
    s.callstatic("Terraria.WorldGen+Hooks", "WorldLoaded")
    countdown(s, "initialCountdown")
    capture_rng(s, "afterWorldLoaded")
    s.callstatic("Terraria.IO.WorldFile", "SetOngoingToTemps")
    player_reg(s)
    s.callm2("scene", "reg", "UpdateSceneMetrics", [])
    player_reg(s)
    s.callm2("biomes", "reg", "UpdateBiomes", [])
    snapshot(s, "load")
    current_clock(s, "load")
    current_critters(s, "load")
    s.getf("lifeMax", "player", "statLifeMax", "i32")
    s.callm2("underworldLayer", "static", "get_UnderworldLayer", [], ret="i32", static_type=TERRARIA_MAIN)
    for slot in (0, 1):
        resident(s, f"load.slot{slot}", slot)


def build(world, frames, seed):
    s = CStream()
    setup(s, world, seed)
    sf2reg(s, TERRARIA_MAIN, "rand")
    s.callm2("retainOuter", "sfield", "set_Item", [("str", OUTER), ("reg", None)],
             static_type=TERRARIA_MAIN, static_field="_rngs")
    s.swap(OUTER)
    capture_rng(s, "initialOuter")
    for tick in range(1, frames+1):
        label = f"f{tick}"
        s.swap(OUTER)
        s.callm2("windyDay", "maininst", "UpdateWindyDayState", [])
        before_frame(s, label + ".inputs")
        snapshot_player(s, label + ".player")
        ambience_reg(s)
        s.callm2("ambience", "reg", "Update", [])
        countdown(s, label + ".counter")
        capture_rng(s, label + ".ambienceRng")
        s.callm2("cloud", "maininst", "updateCloudLayer", [])
        s.callm2("weather", "maininst", "UpdateWeather", [("null", None), ("i32", 0)])
        capture_rng(s, label + ".outerRng")
        s.gets(label + ".windCounter", TERRARIA_MAIN, "windCounter", "i32")
        s.gets(label + ".weatherCounter", TERRARIA_MAIN, "weatherCounter", "i32")
        s.gets(label + ".windTarget", TERRARIA_MAIN, "windSpeedTarget", "f32")
        s.gets(label + ".windCurrent", TERRARIA_MAIN, "windSpeedCurrent", "f32")
        s.b += (bytes([84]) + bstr("Terraria.Main, TerrariaServer") + bstr("_gameUpdateCount")
                + struct.pack("<I", GUC0 + tick))
        s.swap("UpdatePlayers")
        s.calli("Update", WHO)
        s.swap("SpawnNPCs")
        s.callm("spawn", "maininst", "UpdateWorld_SpawnNPCs", [])
        s.setf("player", "immune", "bool", True)
        s.setf("player", "immuneTime", "i32", 60)
        s.swap("UpdateNPCs")
        s.callm("npcStage", "maininst", "UpdateWorld_NPCs", [])
        s.swap("UpdateTime")
        s.callm("timeStage", "maininst", "UpdateWorld_Time", [])
        player_reg(s)
        s.callm2("scan", "reg", "UpdateSceneMetrics", [])
    for slot in (0, 1):
        resident(s, f"end.slot{slot}", slot)
    return s


def read_weather(values, tag):
    fields = {name: values[tag + "." + name] for name in (*WEATHER_FIELDS, "sandstorm", "extremeWindCounter")}
    for name, kind in WEATHER_FIELDS.items():
        if kind == "f32":
            fields[name] = bits(fields[name])
    return fields


def bits(f):
    return struct.unpack("<I", struct.pack("<f", f))[0]


def rng(values, tag):
    return dict(index=int(values[tag + ".index"]), table=[values[f"{tag}.rng{i}"] for i in range(56)])


def parse_marks(log):
    lines = log.splitlines()
    resets, packets = [], {}
    for i, line in enumerate(lines):
        if line == str(RESET):
            assert lines[i+2] == str(FAST), lines[i:i+6]
            resets.append(dict(extreme=bool(int(lines[i+1])), hash=int(lines[i+3])))
        if line == str(PACKET):
            count, player, kind, seed = map(int, lines[i+1:i+5])
            packets.setdefault(count - GUC0 + 1, []).append(dict(player=player, kind=kind, seed=seed))
    return resets, packets


def capture(host, name, frames, seed):
    world = ROOT / (name + ".wld")
    shutil.copyfile(PROBE / "source/seed42_small.wld", world)
    s = build(world, frames, seed)
    (ROOT / (name + ".save") / "Players").mkdir(parents=True, exist_ok=True)
    data, log, ok = run_host(host, OSX, ROOT, name, s.end(), check=False)
    (ROOT / (name + ".trace.txt")).write_text(log)
    if not ok:
        raise RuntimeError(log[-6500:])
    values = {k: v["ret"] if isinstance(v, dict) else v for k, v in s.decode(data)}
    resets, packets = parse_marks(log)
    assert resets and resets[0]["extreme"]
    load = read_weather(values, "load")
    result_frames = []
    cursor = 1
    previous_wind = load["windCounter"]
    for frame in range(1, frames+1):
        label = f"f{frame}"
        fld = lambda k: values[label + "." + k]
        input_data = {k: fld(f"inputs.{k}") for k in (*BASIC_ENV.keys(), "IsItRaining", "IsItAHappyWindyDay",
                                                        "butterflyChance", "TooWindyForButterflies")}
        player_data = {k: fld(f"player.{k}") for k in ("active", "position", "dead", "whoAmI", *ZONES)}
        wind_counter = fld("windCounter")
        hash = None
        if previous_wind <= 1 and wind_counter > 1:
            hash = resets[cursor]
            cursor += 1
        previous_wind = wind_counter
        result_frames.append(dict(inputs=input_data, player=player_data, countdown=fld("counter"),
                                  ambienceRng=rng(values, label + ".ambienceRng"),
                                  outerRng=rng(values, label + ".outerRng"), packets=packets.get(frame, []),
                                  windHash=hash, windCounter=wind_counter, weatherCounter=fld("weatherCounter"),
                                  windTarget=bits(fld("windTarget")), windCurrent=bits(fld("windCurrent"))))
    assert cursor == len(resets), (cursor, resets)
    def slots(prefix):
        return [{k: values[f"{prefix}.slot{slot}.{k}"] for k in NPC_INFO} for slot in (0, 1)]
    result = dict(frames=result_frames, load=load, loadHash=resets[0], savedResidents=slots("load"),
                  finalResidents=slots("end"), lifeMax=values["lifeMax"], underworldLayer=values["underworldLayer"],
                  loadSeed=seed, initialCountdown=values["initialCountdown"],
                  **{k: rng(values, k) for k in ("beforeRabbit", "afterRabbit", "afterWorldLoaded", "initialOuter")})
    (ROOT / (name + ".json")).write_text(json.dumps(result, separators=(",", ":")))
    print("load cursor", result["beforeRabbit"]["index"], "rabbit cursor", result["afterRabbit"]["index"],
          "WorldLoaded cursor", result["afterWorldLoaded"]["index"], "initial timer", result["initialCountdown"])
    print("native packet frame", packets)
    print("resident slots", slots("load"), slots("end"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--frames", type=int, default=6992)
    parser.add_argument("--name", default="forest")
    parser.add_argument("--load-seed", type=int, default=LOAD_SEED)
    parser.add_argument("--reuse-host", action="store_true")
    args = parser.parse_args()
    capture(ROOT / "host" if args.reuse_host else instrument(), args.name, args.frames, args.load_seed)
