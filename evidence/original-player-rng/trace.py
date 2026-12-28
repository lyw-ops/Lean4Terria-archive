#!/usr/bin/env python3
"""Trace calls that advance Main.rand in an isolated Terraria 1.4.5.8 Mono host."""
import argparse
import json
import shutil
import struct
import sys
from pathlib import Path

sys.dont_write_bytecode = True
root = Path(__file__).resolve().parent
source = root.parent / "original-starter-melee/1.4.5.8/native"
sys.path[:0] = [str(source), str(source / "tools")]

from cil_probe import Assembly, T_METHOD, find_method
import plrlib
import meleelib
from melee_capture import FLOOR, PX, R, STAND, arena, ph, tap
from meleelib import MeleeSession, npc_fields, npc_reg, regsetf, spawn_npc

resources = Path("Probe.app/Contents/Resources")
assembly = resources / "TerrariaServer.exe"

def trace_host():
    original = source / "host"
    private = root / "trace-host"
    if not private.exists():
        shutil.copytree(original, private, symlinks=True)
    asm = Assembly(original / assembly)
    data = bytearray(asm.d)
    (_, _, method, rva), = find_method(asm, "Terraria.Utilities.UnifiedRandom", "InternalSample")
    body_addr = asm.off(rva)
    flags, stack, size, locals_token = struct.unpack_from("<HHII", data, body_addr)
    assert flags == 0x3013 and stack == 3
    expected = {
        0x040004BB: "Terraria.Main::rand",
        0x04000596: "Terraria.Main::myPlayer",
        0x0A001493: "System.Diagnostics.StackTrace::.ctor(int,bool)",
        0x0A000041: "System.Object::ToString()",
        0x0A00017B: "System.Console::WriteLine(string)",
    }
    for token, name in expected.items():
        assert asm.token(token) == name, (hex(token), asm.token(token))
    # Active player is slot 1 in the isolated fixture. Ignore unrelated random generators.
    def token_op(opcode, token):
        return bytes([opcode]) + struct.pack("<I", token)
    log = bytes([0x16, 0x16]) + token_op(0x73, 0x0A001493) + token_op(0x6F, 0x0A000041) + token_op(0x28, 0x0A00017B)
    player_guard = token_op(0x7E, 0x04000596) + bytes([0x17, 0x33, len(log)])
    rand_guard = token_op(0x7E, 0x040004BB) + bytes([0x02, 0x33, len(player_guard) + len(log)])
    prefix = rand_guard + player_guard + log
    il = bytes(data[body_addr + 12:body_addr + 12 + size])
    new_body = struct.pack("<HHII", flags, stack, len(prefix) + len(il), locals_token) + prefix + il
    # Place the method copy in the padding of .text and update only its RVA.
    pe = struct.unpack_from("<I", data, 0x3C)[0]
    text = pe + 24 + struct.unpack_from("<H", data, pe + 20)[0]
    assert data[text:text + 5] == b".text"
    virtual_size, base, raw_size, raw_start = struct.unpack_from("<IIII", data, text + 8)
    aligned = (virtual_size + 3) & ~3
    end = aligned + len(new_body)
    assert end <= raw_size and all(b == 0 for b in data[raw_start + aligned:raw_start + end])
    data[raw_start + aligned:raw_start + end] = new_body
    struct.pack_into("<I", data, text + 8, end)
    method_row = asm.tbl_off[T_METHOD] + (method - 1) * sum(asm.schema[T_METHOD])
    struct.pack_into("<I", data, method_row, base + aligned)
    (private / assembly).write_bytes(data)
    return private

def run(private, case, ticks, mana_heat, floor_type, jump):
    world = root / "arena.wld"
    shutil.copyfile(source / "source/seed42_small.wld", world)
    def prepare(stream):
        arena(stream)
        if floor_type != 0:
            for x in range(2036, 2079):
                stream.tile(dict(x=x, y=FLOOR, type=floor_type))
        if mana_heat is not None:
            stream.setf("player", "manaHeat", "f32", mana_heat)
        if case == "wooden_sword":
            spawn_npc(stream, "slimeSpawn", int(PX + 10 + 30), FLOOR * 16, -3)
            for field in ("damage", "defDamage", "knockBackResist"):
                npc_reg(stream, 0)
                regsetf(stream, field, "f32" if field == "knockBackResist" else "i32", 0)
        if case == "contact_death":
            stream.setf("player", "immune", "bool", False)
            stream.setf("player", "immuneTime", "i32", 0)
            stream.setf("player", "statLife", "i32", 4)
            spawn_npc(stream, "slimeSpawn", int(PX + 22), FLOOR * 16, -3)
    name = case
    if mana_heat is not None:
        name += f"-mana-{mana_heat:g}"
    if floor_type != 0:
        name += f"-floor-{floor_type}"
    if jump:
        name += "-jump"
    # Use the same player and item flags as the production combat capture.
    meleelib.PLAYER_F.append(("manaHeat", "f32"))
    session = MeleeSession([(0, 24, 1)], STAND, FLOOR, name, pre=prepare, world=str(world),
                           proj_slots=(0,), npc=npc_fields(0) if case != "quiet" else None)
    (root / (name + ".save/Players")).mkdir(parents=True, exist_ok=True)
    phases = [ph("idle", 3, (), R), ph("jump", 1, ("Jump",), R), ph("land", 70, (), R)] if jump else [
        ph("idle", 8, (), R), *tap(R, 22) * 3]
    frame = 0
    for phase, length, keys, mouse in phases:
        for _ in range(length):
            if frame == ticks:
                break
            session.tick(phase, keys, mouse)
            frame += 1
    def traced_run(name, stream):
        data, log, ok = plrlib.run_host(str(private), plrlib.OSX, str(root), name, stream.end(), check=False)
        (root / (name + ".trace.txt")).write_text(log)
        if not ok:
            raise SystemExit(f"Trace host failed. See {name}.trace.txt")
        return stream.decode(data), log
    meleelib.run_named = traced_run
    head, frames = session.run()
    (root / (name + ".json")).write_text(json.dumps({"head": head, "ticks": frames}))

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("case", choices=["quiet", "wooden_sword", "contact_death"])
    parser.add_argument("--ticks", type=int, default=50)
    parser.add_argument("--mana-heat", type=float)
    parser.add_argument("--floor-type", type=int, default=0)
    parser.add_argument("--jump", action="store_true")
    args = parser.parse_args()
    run(trace_host(), args.case, args.ticks, args.mana_heat, args.floor_type, args.jump)
