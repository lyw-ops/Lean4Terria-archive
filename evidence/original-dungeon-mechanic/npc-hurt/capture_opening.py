#!/usr/bin/env python3
"""Private host and read-back helpers derived from the validated desktop opening probe."""
from pathlib import Path
import struct
import sys

sys.dont_write_bytecode = True
root = Path(__file__).resolve().parent
probe = root.parent.parent / "original-angry-bones" / "probe"
sys.path[:0] = [str(root), str(probe), str(probe / "tools")]
from cil_probe import Assembly, T_METHOD, T_TYPEREF, find_method
from fullworld import GUC0, LOAD_SEED
from droplib import client_init
from craftlib import sets
from forestlib import CStream, WHO, bstr, cells2, npc_reg, player_reg, regf, regidx, regstr, regval, rng_capture, sf2reg
from placelib import draws_between
from safeio import TEMPLATE, WORLD, copy_tree, exclusive, native_process, private_run, regular, sha
from wld_probe import R, parse_file_header, parse_world_header

MARK_MAX = -140012
MARK_RANGE = -140013
RESOURCES = Path("Probe.app/Contents/Resources")
CLOCK = dict(time="f64", dayTime="bool", moonPhase="i32",
             raining="bool", bloodMoon="bool", eclipse="bool", slimeRain="bool", invasionType="i32")
SEED42_SHA = "910d73d83b327cd8c012101b4f0e87ef6a5542c0636d3040e95b9b6222d75652"


def parse_world(data):
    reader = R(data)
    fmt = parse_file_header(reader)
    assert reader.p == fmt["section_offsets_raw"][0]
    header, offsets = parse_world_header(reader)
    assert reader.p == fmt["section_offsets_raw"][1]
    return fmt, header, offsets


def make_host(run):
    private = run / "host"
    copy_tree(TEMPLATE / "host", private, template=True)
    target = private / RESOURCES / "TerrariaServer.exe"
    # Read back the copied image. The PE patch is written to a fresh file in
    # the private run before replacing the private assembly.
    asm = Assembly(regular(target))
    data = bytearray(asm.d)
    pe, = struct.unpack_from("<I", data, 60)
    count, = struct.unpack_from("<H", data, pe + 6)
    header = pe + 24 + struct.unpack_from("<H", data, pe + 20)[0] + 40 * (count - 1)
    assert data[header:header + 6] == b".reloc"
    _, base_rva, size, raw = struct.unpack_from("<IIII", data, header + 8)
    assert len(data) == raw + size
    va, fa = struct.unpack_from("<II", data, pe + 24 + 32)
    checks = {0x040004BB: "Terraria.Main::rand", 0x04000596: "Terraria.Main::myPlayer",
              0x0A001493: "System.Diagnostics.StackTrace::.ctor(int,bool)",
              0x0A000041: "System.Object::ToString()", 0x0A00017B: "System.Console::WriteLine(string)",
              0x0A0006CC: "System.Console::WriteLine(object)"}
    assert all(asm.token(tok) == name for tok, name in checks.items())
    int_type, = (0x01000000 | i for i in range(1, asm.rows[T_TYPEREF] + 1)
                 if asm.typeref_name(i) == "System.Int32")

    def op(code, operand):
        return bytes([code]) + struct.pack("<I", operand)

    def print_int(payload):
        return payload + op(0x8C, int_type) + op(0x28, 0x0A0006CC)

    def player_guard(body):
        return op(0x7E, 0x04000596) + bytes([0x17, 0x33, len(body)]) + body

    def exceptions(address, length, prefix_length):
        start = (address + 12 + length + 3) & ~3
        flags = data[start]
        assert flags in (1, 0x41)
        if flags == 0x41:
            extent = int.from_bytes(data[start + 1:start + 4], "little")
            layout = struct.Struct("<IIIIII")
        else:
            extent = data[start + 1]
            layout = struct.Struct("<HHBHBI")
        table = bytearray(data[start:start + extent])
        for offset in range(4, extent, layout.size):
            kind, source, duration, handler, handler_length, token = layout.unpack_from(table, offset)
            if kind & 1:
                token += prefix_length
            layout.pack_into(table, offset, kind, source + prefix_length, duration,
                             handler + prefix_length, handler_length, token)
        return table

    def patch(owner, method_name, prefix=b"", transform=None, only=None):
        nonlocal size
        (_, _, method, rva), = (entry for entry in find_method(asm, owner, method_name)
                                  if only is None or entry[2] == only)
        address = asm.off(rva)
        if data[address] & 3 == 2:
            flags, depth, length, locals_id, code = 0x3013, 8, data[address] >> 2, 0, address + 1
        else:
            flags, depth, length, locals_id = struct.unpack_from("<HHII", data, address)
            assert flags in (0x3013, 0x301B)
            code = address + 12
        old = bytes(data[code:code+length])
        new_code = prefix + (transform(old) if transform else old)
        method_header = struct.pack("<HHII", flags, max(depth, 3), len(new_code), locals_id)
        start = (size + 3) & ~3
        new_body = method_header + new_code
        if flags & 8:
            new_body += bytes((-len(new_body)) % 4) + exceptions(address, length, len(prefix))
        data.extend(bytes(raw + start - len(data)))
        data.extend(new_body)
        size = start + len(new_body)
        row = asm.tbl_off[T_METHOD] + (method - 1) * sum(asm.schema[T_METHOD])
        struct.pack_into("<I", data, row, base_rva + start)

    def observe_next(il):
        marker = print_int(b"\x20" + struct.pack("<i", MARK_MAX))
        assert len(il) == 0x1f and il[-1] == 0x2a
        output = player_guard(marker + print_int(b"\x03") + print_int(b"\x25"))
        return il[:-1] + output + il[-1:]

    def observe_range(il):
        marker = print_int(b"\x20" + struct.pack("<i", MARK_RANGE))
        output = player_guard(marker + print_int(b"\x03") + print_int(b"\x04") + print_int(b"\x25"))
        assert len(il) == 0x3f and il[0x21:0x23] == b"\x30\x0d" and il[0x2f] == il[0x3e] == 0x2a
        return il[:0x22] + bytes([0x0d + len(output)]) + il[0x23:0x2f] + output + il[0x2f:-1] + output + il[-1:]

    patch("Terraria.Utilities.UnifiedRandom", "Next", transform=observe_next, only=5631)
    patch("Terraria.Utilities.UnifiedRandom", "Next", transform=observe_range, only=5630)
    # The headless host has no CombatText fonts. Substitute only the size
    # used to place the number, leaving NewText's random draws intact.
    for _, _, _, rva in find_method(asm, "Terraria.CombatText", "NewText"):
        code = asm.off(rva) + 12
        if data[code + 0x2a] == 0x7e and asm.token(struct.unpack_from("<I", data, code + 0x2b)[0]) == "Terraria.GameContent.FontAssets::CombatText":
            break
    else:
        raise AssertionError("CombatText font measurement not found")
    measure = struct.unpack_from("<I", data, code + 0x38)[0]
    assert "MeasureString" in asm.token(measure) and data[code + 0x3c] == 0x0c
    projectile_update = asm.off(find_method(asm, "Terraria.Projectile", "Update")[0][3]) + 12
    zero = struct.unpack_from("<I", data, projectile_update + 0x1545)[0]
    assert data[projectile_update + 0x1544] == 0x28 and "Vector2::get_Zero" in asm.token(zero)
    data[code + 0x2a:code + 0x3c] = op(0x28, zero) + bytes(13)
    raw_size = (size + fa - 1) // fa * fa
    data.extend(bytes(raw_size - size))
    struct.pack_into("<III", data, header + 8, size, base_rva, raw_size)
    struct.pack_into("<I", data, header + 36, 0x60000060)
    struct.pack_into("<I", data, pe + 24 + 56, (base_rva + size + va - 1) // va * va)
    patched = target.with_name("TerrariaServer.patched.exe")
    exclusive(patched, data)
    patched.replace(target)
    return private


def snapshot(s, label, register, attributes):
    for name, kind in attributes.items():
        register(s)
        regf(s, name)
        if kind == "f64":
            s.b += bytes([82, 6])
            s.plan.append((f"{label}.{name}", "<Q"))
        else:
            regval(s, f"{label}.{name}", kind)


def scan(s, label):
    player_reg(s)
    s.callm2(label + ".scan", "reg", "UpdateSceneMetrics", [])
    player_reg(s)
    s.callm2(label + ".metrics", "reg", "get_SceneMetrics", [], ret="reg")
    s.callm2(label + ".town", "reg", "get_TownNPCCount", [], ret="i32")


def clock(s, prefix):
    for name, kind in CLOCK.items():
        s.gets(f"{prefix}.{name}", "Terraria.Main", name, kind)
