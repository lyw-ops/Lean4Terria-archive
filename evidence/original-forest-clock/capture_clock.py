#!/usr/bin/env python3
"""Record world load, the first 534 forest ticks, and both clock boundaries."""
import argparse
import json
from pathlib import Path
import shutil
import struct
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent
PROBE = ROOT.parent / "original-forest-spawn/1.4.5.8/probe"
sys.path[:0] = [str(PROBE), str(PROBE / "tools")]
from cil_probe import Assembly, T_METHOD, T_TYPEREF, find_method
from droplib import client_init
from forestlib import CStream, WHO, bstr, npc_reg, player_reg, regf, regstr, regval, rng_capture, sf2reg
from fullworld import GUC0, LOAD_SEED
from placelib import draws_between
from plrlib import OSX, run_host

RESOURCES = Path("Probe.app/Contents/Resources")
CRITTERS = ("fireFlyChance", "fireFlyFriendly", "fireFlyMultiple", "stinkBugChance",
            "butterflyChance", "goldCritterChance")
MARK_IN, MARK_OUT = -210001, -210002


def instrument():
    """Log Main.rand's state at entry and exit of setFireFlyChance."""
    host = PROBE / "host"
    private = ROOT / "host"
    if not private.exists():
        shutil.copytree(host, private, symlinks=True)
    asm = Assembly(host / RESOURCES / "TerrariaServer.exe")
    target = private / RESOURCES / "TerrariaServer.exe"
    if target.is_symlink():
        target.unlink()
    data = bytearray(asm.d)
    pe, = struct.unpack_from("<I", data, 60)
    section_count, = struct.unpack_from("<H", data, pe + 6)
    header = pe + 24 + struct.unpack_from("<H", data, pe + 20)[0] + 40 * (section_count - 1)
    assert data[header:header + 6] == b".reloc"
    _, rva_base, size, raw = struct.unpack_from("<IIII", data, header + 8)
    assert len(data) == raw + size
    va, fa = struct.unpack_from("<II", data, pe + 24 + 32)

    rand_token = 0x040004BB
    inext_token, = (0x04000000 | i for i in range(1, asm.rows[4] + 1)
                    if asm.token(0x04000000 | i) == "Terraria.Utilities.UnifiedRandom::inext")
    array_token, = (0x04000000 | i for i in range(1, asm.rows[4] + 1)
                    if asm.token(0x04000000 | i) == "Terraria.Utilities.UnifiedRandom::SeedArray")
    int_type, = (0x01000000 | i for i in range(1, asm.rows[T_TYPEREF] + 1)
                 if asm.typeref_name(i) == "System.Int32")
    # The instrumentation reads two private fields from the same assembly.
    # Widen access only in the private instrumented copy.
    for token in (inext_token, array_token):
        row = asm.tbl_off[4] + ((token & 0xffffff) - 1) * sum(asm.schema[4])
        flags, = struct.unpack_from("<H", data, row)
        assert flags & 7 == 1
        struct.pack_into("<H", data, row, (flags & ~7) | 3)
    assert asm.token(rand_token) == "Terraria.Main::rand"
    assert asm.token(0x0A0006CC) == "System.Console::WriteLine(object)"

    def op(code, operand):
        return bytes([code]) + struct.pack("<I", data_int(operand))

    def write_int(value):
        return value + op(0x8c, int_type) + op(0x28, 0x0A0006CC)

    rand = op(0x7e, rand_token)
    arr = rand + op(0x7b, array_token)

    def dump(marker):
        code = write_int(op(0x20, marker)) + write_int(rand + op(0x7b, inext_token))
        for i in range(56):
            code += write_int(arr + op(0x20, i) + b"\x94")  # ldelem.i4
        return code

    (_, _, method, rva), = find_method(asm, "Terraria.NPC", "setFireFlyChance")
    body = asm.off(rva)
    flags, depth, length, locals_id = struct.unpack_from("<HHII", data, body)
    assert flags == 0x3013
    original = bytes(data[body + 12:body + 12 + length])
    assert original[-1:] == b"\x2a"
    # Callers have installed Main.rand by the time they enter. Still preserve
    # the original null case by observing after its fallback initialization.
    entry = 0x1f
    assert original[:7] == rand + b"\x2d\x18"
    # Both the null initialization and the non-null branch enter at IL_001f.
    # The suffix begins at the original ret, which is also a branch target.
    code = original[:entry] + dump(MARK_IN) + original[entry:-1] + dump(MARK_OUT) + original[-1:]
    start = (size + 3) & ~3
    method_body = struct.pack("<HHII", flags, max(depth, 2), len(code), locals_id) + code
    data.extend(bytes(raw + start - len(data)))
    data.extend(method_body)
    size = start + len(method_body)
    row = asm.tbl_off[T_METHOD] + (method - 1) * sum(asm.schema[T_METHOD])
    struct.pack_into("<I", data, row, rva_base + start)
    raw_size = (size + fa - 1) // fa * fa
    data.extend(bytes(raw_size - size))
    struct.pack_into("<III", data, header + 8, size, rva_base, raw_size)
    struct.pack_into("<I", data, header + 36, 0x60000060)
    struct.pack_into("<I", data, pe + 24 + 56, (rva_base + size + va - 1) // va * va)
    target.write_bytes(data)
    return private


def data_int(value):
    return value & 0xffffffff


def capture_rng(s, prefix):
    rng_capture(s, prefix + ".")
    sf2reg(s, "Terraria.Main", "rand")
    regf(s, "inext")
    regstr(s, prefix + ".index")


def current_clock(s, prefix):
    s.gets(prefix + ".time", "Terraria.Main", "time", "f64")
    s.gets(prefix + ".day", "Terraria.Main", "dayTime", "bool")
    s.gets(prefix + ".dayRate", "Terraria.Main", "dayRate", "i32")
    s.gets(prefix + ".moon", "Terraria.Main", "moonPhase", "i32")


def current_critters(s, prefix):
    for name in CRITTERS:
        s.gets(f"{prefix}.{name}", "Terraria.NPC", name, "i32")


def advance(s, frame, prefix, detailed=False):
    s.b += (bytes([84]) + bstr("Terraria.Main, TerrariaServer") + bstr("_gameUpdateCount") +
            struct.pack("<I", GUC0 + frame))
    s.swap("UpdatePlayers")
    s.calli("Update", WHO)
    current_clock(s, prefix + ".spawn")
    current_critters(s, prefix + ".spawn")
    s.swap("SpawnNPCs")
    s.callm("spawnNPCs", "maininst", "UpdateWorld_SpawnNPCs", [])
    current_clock(s, prefix + ".afterSpawn")
    s.swap("SpawnNPC")
    capture_rng(s, prefix + ".spawnRng")
    for slot in (2, 3):
        for member, fmt in (("active", "bool"), ("netID", "i32")):
            npc_reg(s, slot)
            regf(s, member)
            regval(s, f"{prefix}.slot{slot}.{member}", fmt)
    s.setf("player", "immune", "bool", True)
    s.setf("player", "immuneTime", "i32", 60)
    s.swap("UpdateNPCs")
    s.callm("updateNPCs", "maininst", "UpdateWorld_NPCs", [])
    current_clock(s, prefix + ".beforeTime")
    s.swap("UpdateTime")
    capture_rng(s, prefix + ".timeRngBefore")
    s.callm("time", "maininst", "UpdateWorld_Time", [])
    current_clock(s, prefix + ".afterTime")
    current_critters(s, prefix + ".afterTime")
    capture_rng(s, prefix + ".timeRngAfter")
    if detailed:
        s.swap("SpawnNPC")
        capture_rng(s, prefix + ".spawnRngAfterTime")
    player_reg(s)
    s.callm2(prefix + ".scan", "reg", "UpdateSceneMetrics", [])


def build(world, frames):
    s = CStream()
    s.info()
    s.setf("Main", "dedServ", "bool", True)
    s.new_main()
    s.callstatic("Terraria.Lang", "InitializeLegacyLocalization")
    s.callmain("Initialize")
    s.set_world(str(world))
    s.seed(LOAD_SEED)
    capture_rng(s, "loadBefore")
    current_critters(s, "initialCritters")
    s.callstatic("Terraria.WorldGen", "serverLoadWorldCallBack")
    capture_rng(s, "loadAfter")
    current_clock(s, "loaded")
    current_critters(s, "loaded")
    s.gets("tempTime", "Terraria.IO.WorldFile", "_tempTime", "f64")
    s.gets("tempDay", "Terraria.IO.WorldFile", "_tempDayTime", "bool")
    s.gets("anniversary", "Terraria.Main", "tenthAnniversaryWorld", "bool")
    s.gets("loadFailed", "Terraria.WorldGen", "loadFailed", "bool")
    s.setf("Main", "netMode", "i32", 0)
    client_init(s)
    s.new_player()
    s.register(WHO)
    s.setf("player", "active", "bool", True)
    s.spawn(1)
    s.setf("Main", "myPlayer", "i32", WHO)
    player_reg(s)
    s.callm2("scanInitial", "reg", "UpdateSceneMetrics", [])
    player_reg(s)
    s.callm2("biomesInitial", "reg", "UpdateBiomes", [])
    current_clock(s, "spawned")
    s.swap("SpawnNPC")
    capture_rng(s, "spawnInitial")
    s.swap("UpdateTime")
    capture_rng(s, "timeInitial")
    for frame in range(1, frames + 1):
        advance(s, frame, f"f{frame}", detailed=True)
    for batch, day, start in (("dusk", True, 53998.0), ("dawn", False, 32398.0)):
        s.setf("Main", "time", "f64", start)
        s.setf("Main", "dayTime", "bool", day)
        for tick in range(1, 5):
            frame += 1
            advance(s, frame, f"{batch}{tick}", detailed=True)
    for anniversary in (False, True):
        s.setf("Main", "tenthAnniversaryWorld", "bool", anniversary)
        for seed in range(1, 33):
            s.seed(seed)
            s.callstatic("Terraria.NPC", "setFireFlyChance")
            current_critters(s, f"seed{int(anniversary)}.{seed}")
    return s


def raw_taps(log):
    lines = log.splitlines()
    tables = []
    for i, line in enumerate(lines):
        if line not in (str(MARK_IN), str(MARK_OUT)):
            continue
        table = list(map(int, lines[i + 1:i + 58]))
        assert len(table) == 57
        tables.append((int(line), dict(index=table[0], table=table[1:])))
    assert len(tables) % 2 == 0
    result = []
    for left, right in zip(tables[::2], tables[1::2]):
        assert left[0] == MARK_IN and right[0] == MARK_OUT
        result.append(dict(before=left[1], after=right[1]))
    return result


def capture(args):
    host = instrument()
    world = ROOT / "seed42-small-copy.wld"
    shutil.copyfile(PROBE / "source/seed42_small.wld", world)
    s = build(world, args.frames)
    name = "clock"
    (ROOT / (name + ".save") / "Players").mkdir(parents=True, exist_ok=True)
    binary, output, ok = run_host(host, OSX, ROOT, name, s.end(), check=False)
    (ROOT / "clock.trace.txt").write_text(output)
    if not ok:
        raise RuntimeError(output[-6000:])
    flat = {k: v["ret"] if isinstance(v, dict) and "ret" in v else v for k, v in s.decode(binary)}
    assert not flat["loadFailed"]
    taps = raw_taps(output)
    assert len(taps) == 66, len(taps)  # load, dusk and independent seeds

    def state(label):
        return {name: flat[f"{label}.{name}"] for name in ("time", "day", "dayRate", "moon")}

    def critters(label):
        return {name: flat[f"{label}.{name}"] for name in CRITTERS}

    def rng(label):
        return dict(index=int(flat[label + ".index"]), table=[flat[f"{label}.rng{i}"] for i in range(56)])

    def row(label):
        return {**{stage: state(label + "." + stage) for stage in
                   ("spawn", "afterSpawn", "beforeTime", "afterTime")},
                **{stream: rng(label + "." + stream) for stream in
                   ("spawnRng", "timeRngBefore", "timeRngAfter", "spawnRngAfterTime")},
                "crittersBeforeTime": critters(label + ".spawn"),
                "crittersAfterTime": critters(label + ".afterTime"),
                "slots": [[flat[f"{label}.slot{slot}.active"], flat[f"{label}.slot{slot}.netID"]]
                          for slot in (2, 3)]}

    before_load, after_load = rng("loadBefore"), rng("loadAfter")
    pre, _ = draws_between(before_load["index"], before_load["table"], taps[0]["before"]["table"], cap=100000)
    roll, _ = draws_between(taps[0]["before"]["index"], taps[0]["before"]["table"], taps[0]["after"]["table"])
    post, _ = draws_between(taps[0]["after"]["index"], taps[0]["after"]["table"], after_load["table"])
    result = dict(
        loadSeed=LOAD_SEED, loadBefore=before_load, loadAfter=after_load, loadTap=taps[0],
        loadDraws=[pre, roll, post], initialCritters=critters("initialCritters"),
        loaded=dict(clock=state("loaded"), critters=critters("loaded"), tempTime=flat["tempTime"],
                    tempDay=flat["tempDay"], anniversary=flat["anniversary"]),
        spawned=state("spawned"), spawnInitial=rng("spawnInitial"), timeInitial=rng("timeInitial"),
        frames=[row(f"f{i}") for i in range(1, args.frames + 1)],
        dusk=[row(f"dusk{i}") for i in range(1, 5)], dawn=[row(f"dawn{i}") for i in range(1, 5)],
        duskTap=taps[1],
        seeded=[dict(seed=seed, anniversary=anniversary,
                     critters=critters(f"seed{int(anniversary)}.{seed}"),
                     **taps[1 + int(anniversary) * 32 + seed])
                for anniversary in (False, True) for seed in range(1, 33)])
    (ROOT / "clock.json").write_text(json.dumps(result, separators=(",", ":")))
    print("loaded", result["loaded"])
    print("load Main.rand draws before / inside / after setFireFlyChance:", result["loadDraws"])
    for i in (1, min(148, args.frames), args.frames):
        r = result["frames"][i-1]
        print("frame", i, "spawn", r["spawn"], "after time", r["afterTime"], "slots", r["slots"])
    for batch in ("dusk", "dawn"):
        print(batch, [(r["spawn"]["time"], r["spawn"]["day"], r["afterTime"]["time"], r["afterTime"]["day"])
                      for r in result[batch]])
    print("setFireFlyChance captures:", len(taps))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--frames", type=int, default=534)
    capture(parser.parse_args())
