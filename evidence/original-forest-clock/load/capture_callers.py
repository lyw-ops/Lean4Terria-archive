#!/usr/bin/env python3
"""Trace original Main.rand calls through a private copy of the load and time code."""
from collections import Counter
import json
from pathlib import Path
import shutil
import struct
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
from capture_clock import (PROBE, RESOURCES, LOAD_SEED, OSX, WHO, Assembly, T_METHOD,
                           CStream, capture_rng, current_critters, current_clock, client_init, find_method, run_host, sf2reg, regf, regval)
from wld_probe import R, parse_file_header, parse_world_header


def instrument():
    host = PROBE / "host"
    private = ROOT / "host"
    if not private.exists():
        shutil.copytree(host, private, symlinks=True)
    target = private / RESOURCES / "TerrariaServer.exe"
    if target.is_symlink():
        target.unlink()
    asm = Assembly(host / RESOURCES / "TerrariaServer.exe")
    data = bytearray(asm.d)
    pe, = struct.unpack_from("<I", data, 60)
    count, = struct.unpack_from("<H", data, pe + 6)
    header = pe + 24 + struct.unpack_from("<H", data, pe + 20)[0] + 40 * (count - 1)
    assert data[header:header+6] == b".reloc"
    _, base, size, raw = struct.unpack_from("<IIII", data, header + 8)
    assert len(data) == raw + size
    va, fa = struct.unpack_from("<II", data, pe + 24 + 32)
    tokens = {0x040004BB: "Terraria.Main::rand", 0x04000596: "Terraria.Main::myPlayer",
              0x0A001493: "System.Diagnostics.StackTrace::.ctor(int,bool)",
              0x0A000041: "System.Object::ToString()", 0x0A00017B: "System.Console::WriteLine(string)"}
    assert all(asm.token(token) == name for token, name in tokens.items())

    def op(code, operand):
        return bytes([code]) + struct.pack("<I", operand)

    # A StackTrace is collected only for the generator currently in Main.rand.
    event = (b"\x16\x16" + op(0x73, 0x0A001493) + op(0x6f, 0x0A000041) + op(0x28, 0x0A00017B))
    event = op(0x7e, 0x04000596) + bytes([0x17, 0x33, len(event)]) + event
    prefix = op(0x7e, 0x040004BB) + bytes([0x02, 0x33, len(event)]) + event
    (_, _, method, rva), = find_method(asm, "Terraria.Utilities.UnifiedRandom", "InternalSample")
    address = asm.off(rva)
    flags, depth, length, locals_id = struct.unpack_from("<HHII", data, address)
    assert flags == 0x3013
    code = prefix + data[address + 12:address + 12 + length]
    start = (size + 3) & ~3
    data.extend(bytes(raw + start - len(data)))
    data.extend(struct.pack("<HHII", flags, max(2, depth), len(code), locals_id) + code)
    size = len(data) - raw
    row = asm.tbl_off[T_METHOD] + (method - 1) * sum(asm.schema[T_METHOD])
    struct.pack_into("<I", data, row, base + start)
    padded = (size + fa - 1) // fa * fa
    data.extend(bytes(padded - size))
    struct.pack_into("<III", data, header + 8, size, base, padded)
    struct.pack_into("<I", data, header + 36, 0x60000060)
    struct.pack_into("<I", data, pe + 24 + 56, (base + size + va - 1) // va * va)
    target.write_bytes(data)
    return private


def build(world):
    s = CStream()
    s.info()
    s.setf("Main", "dedServ", "bool", True)
    s.new_main()
    s.callstatic("Terraria.Lang", "InitializeLegacyLocalization")
    s.callmain("Initialize")
    s.set_world(str(world))
    s.seed(LOAD_SEED)
    s.setf("Main", "myPlayer", "i32", WHO)
    capture_rng(s, "loadBefore")
    s.callstatic("Terraria.WorldGen", "serverLoadWorldCallBack")
    capture_rng(s, "loadAfter")
    current_clock(s, "loaded")
    current_critters(s, "loaded")
    sf2reg(s, "Terraria.Main", "AmbienceServer")
    regf(s, "_updatesUntilNextAttempt")
    regval(s, "ambienceDelay", "i32")
    for field in ("cloudBGActive", "cloudBGAlpha"):
        s.gets(field, "Terraria.Main", field, "f32")
    s.gets("weatherCounter", "Terraria.Main", "weatherCounter", "i32")
    s.gets("windSpeedTarget", "Terraria.Main", "windSpeedTarget", "f32")
    s.gets("windSpeedCurrent", "Terraria.Main", "windSpeedCurrent", "f32")
    s.setf("Main", "netMode", "i32", 0)
    client_init(s)
    s.setf("Main", "myPlayer", "i32", 255)

    s.new_player()
    s.register(WHO)
    s.setf("player", "active", "bool", True)
    s.spawn(1)
    s.setf("Main", "myPlayer", "i32", WHO)
    s.swap("UpdateTime")
    for i in range(3):
        s.callm("timeUpdate", "maininst", "UpdateWorld_Time", [])
        capture_rng(s, f"time{i}")
    return s


def main():
    host = instrument()
    world = ROOT / "callers.wld"
    shutil.copyfile(PROBE / "source/seed42_small.wld", world)
    s = build(world)
    (ROOT / "callers.save/Players").mkdir(parents=True, exist_ok=True)
    data, log, ok = run_host(host, OSX, ROOT, "callers", s.end(), check=False)
    (ROOT / "callers.trace.txt").write_text(log)
    if not ok:
        raise RuntimeError(log[-6000:])
    flat = {key: value["ret"] if isinstance(value, dict) else value for key, value in s.decode(data)}
    reader = R(world.read_bytes())
    reader.p = parse_file_header(reader)["section_offsets_raw"][0]
    header, _ = parse_world_header(reader)
    flat["savedCloudBGActive"] = header["cloudBGActive"]
    entries = []
    for line in log.splitlines():
        if line.startswith("  at Terraria.Utilities.UnifiedRandom.InternalSample "):
            entries.append([])
        elif entries and line.startswith("  at "):
            text = line.removeprefix("  at ")
            if not text.startswith("Terraria.Utilities.UnifiedRandom."):
                entries[-1].append(text.split(" (", 1)[0])
    load, time = [], []
    for entry in entries:
        if "Terraria.WorldGen.serverLoadWorldCallBack" in entry:
            load.append(entry[:entry.index("Terraria.WorldGen.serverLoadWorldCallBack")+1])
        elif "Terraria.Main.UpdateWorld_Time" in entry:
            time.append(entry[:entry.index("Terraria.Main.UpdateWorld_Time")+1])
    assert len(load) == int(flat["loadAfter.index"]) == 11
    for i, call in enumerate(load, 1):
        print(f"load draw {i:2}: {' <- '.join(call)}")
    print("weatherCounter at load", flat["weatherCounter"], "ambienceDelay", flat["ambienceDelay"])
    print("time callers", *Counter(tuple(e) for e in time).items(), sep="\n")
    print("time stream indices", [flat[f"time{i}.index"] for i in range(3)])
    (ROOT / "callers.json").write_text(json.dumps(dict(load=load, time=time, data=flat), indent=2))


if __name__ == "__main__":
    main()
