#!/usr/bin/env python3
"""Read actual GUID entropy in private vanilla weather stages."""
import argparse
import json
from pathlib import Path
import shutil
import struct
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent / "extended"
sys.path.insert(0, str(ROOT.parent.parent))
from capture_clock import (PROBE, RESOURCES, OSX, WHO, GUC0, LOAD_SEED, Assembly, T_METHOD, T_TYPEREF,
                           CStream, capture_rng, current_clock, current_critters, find_method, run_host,
                           npc_reg, player_reg, regf, regval, sf2reg, bstr)
from capture_weather import WEATHER_FIELDS, weather
from craftlib import sets
from fullworld import base

RESET_MARK = -270001
SEED_MARK = -270002
OUTER_KEY = "ProbeOuterWeather"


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
    header = pe + 24 + struct.unpack_from("<H", data, pe + 20)[0] + 40 * (count - 1)
    assert data[header:header+6] == b".reloc"
    _, base_rva, size, raw = struct.unpack_from("<IIII", data, header + 8)
    va, fa = struct.unpack_from("<II", data, pe + 24 + 32)
    assert len(data) == raw + size
    assert asm.token(0x0A0006CC) == "System.Console::WriteLine(object)"
    int_type, = (0x01000000 | i for i in range(1, asm.rows[T_TYPEREF] + 1)
                 if asm.typeref_name(i) == "System.Int32")

    def op(code, operand):
        return bytes([code]) + struct.pack("<I", operand & 0xffffffff)

    def write_int(expr):
        return expr + op(0x8C, int_type) + op(0x28, 0x0A0006CC)

    def relocate(owner, name, transform):
        _, _, method, rva = find_method(asm, owner, name)[0]
        address = asm.off(rva)
        if data[address] & 3 == 2:
            length, depth, locals_id, offset, flags = data[address] >> 2, 8, 0, 1, 0x3003
        else:
            flags, depth, length, locals_id = struct.unpack_from("<HHII", data, address)
            assert flags in (0x3003, 0x3013), (name, flags)
            offset = 12
        code = transform(bytes(data[address+offset:address+offset+length]))
        start = (len(data) - raw + 3) & ~3
        data.extend(bytes(raw + start - len(data)))
        data.extend(struct.pack("<HHII", flags, max(depth, 3), len(code), locals_id) + code)
        row = asm.tbl_off[T_METHOD] + (method - 1) * sum(asm.schema[T_METHOD])
        struct.pack_into("<I", data, row, base_rva + start)

    def observe_hash(code):
        # Preserve the native hash already on the evaluation stack before conv.i8.
        assert code[0x13] == 0x6A and code[-1] == 0x2A
        return code[:0x13] + write_int(op(0x20, SEED_MARK)) + write_int(b"\x25") + code[0x13:]

    relocate("Terraria.Main", "ResetWindCounter",
             lambda code: write_int(op(0x20, RESET_MARK)) + write_int(b"\x02") + code)
    relocate("Terraria.Utilities.FastRandom", "CreateWithRandomSeed", observe_hash)
    size = len(data) - raw
    padded = (size + fa - 1) // fa * fa
    data.extend(bytes(padded - size))
    struct.pack_into("<III", data, header + 8, size, base_rva, padded)
    struct.pack_into("<I", data, header + 36, 0x60000060)
    struct.pack_into("<I", data, pe + 24 + 56, (base_rva + size + va - 1) // va * va)
    target.write_bytes(data)
    return private


def snapshot(s, label):
    weather(s, label)
    s.gets(label + ".extremeWindCounter", "Terraria.Main", "extremeWindCounter", "i32")


def resident(s, label, slot):
    for name, kind in (("active", "bool"), ("type", "i32"), ("townNPC", "bool")):
        npc_reg(s, slot)
        regf(s, name)
        regval(s, f"{label}.{name}", kind)


def build(world, frames, expire, simultaneous, use_load_outer):
    s = CStream()
    base(s, world)
    s.new_player()
    s.register(WHO)
    s.setf("player", "active", "bool", True)
    s.spawn(1)
    s.setf("Main", "myPlayer", "i32", WHO)
    player_reg(s)
    s.callm2("spawnscan", "reg", "UpdateSceneMetrics", [])
    player_reg(s)
    s.callm2("spawnbiomes", "reg", "UpdateBiomes", [])
    s.setf("Main", "gameMenu", "bool", False)

    snapshot(s, "load")
    current_clock(s, "load")
    current_critters(s, "load")
    s.getf("lifeMax", "player", "statLifeMax", "i32")
    for slot in (0, 1):
        resident(s, f"load.slot{slot}", slot)
    if expire or simultaneous:
        sets(s, "Terraria.Main", "weatherCounter", "i32", 3)
    if simultaneous:
        sets(s, "Terraria.Main", "windCounter", "i32", 3)
        sets(s, "Terraria.Main", "extremeWindCounter", "i32", 1)
        s.setf("Main", "cloudBGActive", "f32", -3.0)
    snapshot(s, "initial")
    if use_load_outer:
        # Keep the real loader's generator by reference when the probe
        # manually enters and leaves the named inner-world RNG scopes.
        sf2reg(s, "Terraria.Main", "rand")
        s.callm2("retainOuter", "sfield", "set_Item", [("str", OUTER_KEY), ("reg", None)],
                 static_type="Terraria.Main", static_field="_rngs")
    s.swap(OUTER_KEY)
    capture_rng(s, "initial.outerRng")
    s.swap("UpdateTime")
    capture_rng(s, "initial.timeRng")
    for tick in range(1, frames + 1):
        label = f"f{tick}"
        # Keep weather on one explicit fixture stream so the native real
        # UpdateTime and NPC stages preserve their named RNG scopes.
        s.swap(OUTER_KEY)
        s.callm2("windyDay", "maininst", "UpdateWindyDayState", [])
        s.callm2("cloud", "maininst", "updateCloudLayer", [])
        s.callm2("weather", "maininst", "UpdateWeather", [("null", None), ("i32", 0)])
        snapshot(s, label + ".weather")
        capture_rng(s, label + ".outerRng")
        s.b += bytes([84]) + bstr("Terraria.Main, TerrariaServer") + bstr("_gameUpdateCount") + struct.pack("<I", GUC0 + tick)
        s.swap("UpdatePlayers")
        s.calli("Update", WHO)
        s.swap("SpawnNPCs")
        s.callm("spawnNPCs", "maininst", "UpdateWorld_SpawnNPCs", [])
        s.swap("SpawnNPC")
        capture_rng(s, label + ".spawnRng")
        s.setf("player", "immune", "bool", True)
        s.setf("player", "immuneTime", "i32", 60)
        s.swap("UpdateNPCs")
        s.callm("npcStage", "maininst", "UpdateWorld_NPCs", [])
        s.swap("UpdateTime")
        s.callm("timeStage", "maininst", "UpdateWorld_Time", [])
        current_clock(s, label + ".time")
        s.gets(label + ".slimeRainTime", "Terraria.Main", "slimeRainTime", "f64")
        s.gets(label + ".rain", "Terraria.Main", "raining", "bool")
        s.gets(label + ".sandstorm", "Terraria.GameContent.Events.Sandstorm", "Happening", "bool")
        capture_rng(s, label + ".timeRng")
        player_reg(s)
        s.callm2("scan", "reg", "UpdateSceneMetrics", [])
    for slot in (0, 1):
        resident(s, f"end.slot{slot}", slot)
    return s


def capture(host, frames, expire, simultaneous, use_load_outer):
    name = ("weather-simultaneous" if simultaneous else "weather-expiry" if expire
            else "weather-loaded-rng" if use_load_outer else "weather-long")
    world = ROOT / (name + ".wld")
    shutil.copyfile(PROBE / "source/seed42_small.wld", world)
    s = build(world, frames, expire, simultaneous, use_load_outer)
    (ROOT / (name + ".save") / "Players").mkdir(parents=True, exist_ok=True)
    data, log, ok = run_host(host, OSX, ROOT, name, s.end(), check=False)
    (ROOT / (name + ".trace.txt")).write_text(log)
    if not ok:
        raise RuntimeError(log[-6000:])
    flat = {k: v["ret"] if isinstance(v, dict) else v for k, v in s.decode(data)}

    def fields(label, keys):
        return {key: flat[label + "." + key] for key in keys}

    def weather_bits(label):
        values = fields(label, (*WEATHER_FIELDS, "sandstorm", "extremeWindCounter"))
        for field, kind in WEATHER_FIELDS.items():
            if kind == "f32":
                values[field] = struct.unpack("<I", struct.pack("<f", values[field]))[0]
        return values

    def rng(label):
        return dict(index=int(flat[label + ".index"]), table=[flat[f"{label}.rng{i}"] for i in range(56)])

    lines = log.splitlines()
    resets = []
    for i, line in enumerate(lines):
        if line == str(RESET_MARK):
            assert lines[i+2] == str(SEED_MARK), lines[i:i+6]
            resets.append(dict(extreme=bool(int(lines[i+1])), hash=int(lines[i+3])))
    assert resets[0]["extreme"]
    loaded = weather_bits("load")
    initial = weather_bits("initial")
    result_frames = []
    previous = initial["windCounter"]
    current_reset = 1
    for tick in range(1, frames+1):
        label = f"f{tick}"
        after = weather_bits(label + ".weather")
        reset = None
        if previous <= 1 and after["windCounter"] > 0:
            reset = resets[current_reset]
            current_reset += 1
            print("wind reset", tick, reset, after["windCounter"], after["extremeWindCounter"],
                  after["windSpeedTarget"], after["windSpeedCurrent"], flush=True)
        if tick == initial["weatherCounter"]:
            print("weather reset", tick, after["weatherCounter"], after["numClouds"], flush=True)
        result_frames.append(dict(
            afterWeather=after, fastReset=reset, outerRng=rng(label + ".outerRng"),
            spawnRng=rng(label + ".spawnRng"), timeRng=rng(label + ".timeRng"),
            clock=fields(label + ".time", ("time", "day", "moon", "dayRate")),
            slimeRainTime=flat[label + ".slimeRainTime"],
            raining=flat[label + ".rain"], sandstorm=flat[label + ".sandstorm"]))
        previous = after["windCounter"]
    assert current_reset == len(resets), (current_reset, resets)
    result = dict(loaded=loaded, initial=initial, initialReset=resets[0], lifeMax=flat["lifeMax"],
                  loadSeed=LOAD_SEED, outerFromLoad=use_load_outer, simultaneous=simultaneous,
                  clock=fields("load", ("time", "day", "moon", "dayRate")),
                  initialOuter=rng("initial.outerRng"), initialTime=rng("initial.timeRng"),
                  critters=fields("load", ("fireFlyChance", "fireFlyFriendly", "fireFlyMultiple",
                                            "stinkBugChance", "butterflyChance", "goldCritterChance")),
                  savedResidents=[fields(f"load.slot{slot}", ("active", "type", "townNPC")) for slot in (0, 1)],
                  finalResidents=[fields(f"end.slot{slot}", ("active", "type", "townNPC")) for slot in (0, 1)],
                  frames=result_frames)
    (ROOT / (name + ".json")).write_text(json.dumps(result, separators=(",", ":")))
    print("loaded", loaded, "wind entropy", resets[0])
    print(len(result_frames), "frames, final resident slots", result["finalResidents"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--frames", type=int, default=2760)
    parser.add_argument("--expire", action="store_true")
    parser.add_argument("--simultaneous", action="store_true")
    parser.add_argument("--use-load-outer", action="store_true")
    parser.add_argument("--reuse-host", action="store_true")
    args = parser.parse_args()
    ROOT.mkdir(exist_ok=True)
    host = ROOT / "host" if args.reuse_host else instrument()
    capture(host, args.frames, args.expire, args.simultaneous, args.use_load_outer)
