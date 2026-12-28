#!/usr/bin/env python3
"""Trace the isolated 1.4.5.8 PickTile/CheckSign path and its in-world RNG."""
import argparse
import hashlib
import itertools
import json
import re
import shutil
import struct
import sys
from pathlib import Path

sys.dont_write_bytecode = True
root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parent))
from capture import ITEM, arena, fields, result_fields, trace
from cil_probe import Assembly, T_METHOD, T_TYPEREF, find_method
from framelib import cells2
from melee_capture import CStream, FLOOR, STAND, collect_rng, draws_between, setup_native
from meleelib import npc_reg, player_reg, regf, regidx, regsetf, regstr, sf2reg
from plrlib import OSX, run_host
from voidlib import wi_reg

trace.root = root
workspace = root.parents[2]
old_source = workspace / ".lake/original-gravestone-integration/desktop-played.wld"
old_record = old_source.with_name("desktop-readback.json")
offsets = {"tl": (0, 0), "bl": (0, 1), "tr": (1, 0), "br": (1, 1),
           "left": (0, 2), "right": (1, 2)}
events = {
    -120011: ("KillTile", 3),
    -120012: ("CheckSign", 2),
    -120013: ("KillSign", 2),
}


def instrument_host(host):
    """Observe method entry with indexes and fail flag. Method bodies stay intact."""
    path = host / trace.assembly
    asm = Assembly(path)
    data = bytearray(asm.d)
    int32, = (0x01000000 | rid for rid in range(1, asm.rows[T_TYPEREF] + 1)
              if asm.typeref_name(rid) == "System.Int32")
    assert asm.token(0x0A0006CC) == "System.Console::WriteLine(object)"
    assert asm.token(0x04000596) == "Terraria.Main::myPlayer"

    def op(opcode, operand):
        return bytes([opcode]) + struct.pack("<I", operand)

    def emit(value):
        return value + op(0x8C, int32) + op(0x28, 0x0A0006CC)

    pe = struct.unpack_from("<I", data, 0x3C)[0]
    section_count, = struct.unpack_from("<H", data, pe + 6)
    section = pe + 24 + struct.unpack_from("<H", data, pe + 20)[0] + 40 * (section_count - 1)
    assert data[section:section + 6] == b".reloc"
    _, base, size, raw = struct.unpack_from("<IIII", data, section + 8)
    assert len(data) == raw + size
    virtual_alignment, file_alignment = struct.unpack_from("<II", data, pe + 24 + 32)
    for marker, (name, arity) in events.items():
        namespace = "Terraria.Sign" if name == "KillSign" else "Terraria.WorldGen"
        (_, _, method, rva), = find_method(asm, namespace, name)
        address = asm.off(rva)
        flags, depth, length, locals_token = struct.unpack_from("<HHII", data, address)
        assert flags == 0x3013
        output = emit(bytes([0x20]) + struct.pack("<i", marker))
        output += b"".join(emit(bytes([0x02 + index])) for index in range(arity))
        guard = op(0x7E, 0x04000596) + bytes([0x17, 0x33, len(output)])
        original = data[address + 12:address + 12 + length]
        new_body = struct.pack("<HHII", flags, depth, length + len(guard + output), locals_token)
        new_body += guard + output + original
        start = (size + 3) & ~3
        size = start + len(new_body)
        data.extend(b"\0" * (raw + start - len(data)))
        data.extend(new_body)
        method_row = asm.tbl_off[T_METHOD] + (method - 1) * sum(asm.schema[T_METHOD])
        struct.pack_into("<I", data, method_row, base + start)
    raw_size = (size + file_alignment - 1) // file_alignment * file_alignment
    end = (base + size + virtual_alignment - 1) // virtual_alignment * virtual_alignment
    data.extend(b"\0" * (raw_size - size))
    struct.pack_into("<III", data, section + 8, size, base, raw_size)
    struct.pack_into("<I", data, section + 36, 0x60000060)
    struct.pack_into("<I", data, pe + 24 + 56, end)
    path.write_bytes(data)


def call(s, tag, method, args, result="i32", cls="Terraria.WorldGen"):
    s.callm2(tag, "static", method, args, ret=result, static_type=cls)


def sign(s, tag, x, y, create=False):
    call(s, tag, "ReadSign", [("i32", x), ("i32", y), ("bool", create)], cls="Terraria.Sign")


def grave_tiles(s, x, y, style):
    for dx, dy in itertools.product(range(2), repeat=2):
        s.tile(dict(x=x+dx, y=y+dy, type=85, frameX=36*style+18*dx, frameY=18*dy))


def snapshot(s, tag, box):
    s.dump2(tag + ".cells", *box)
    s.items(tag + ".items")
    for index in range(2):
        fields(s, f"{tag}.item{index}", lambda stream: wi_reg(stream, index), ITEM)
    call(s, tag + ".ghosts", "CountNPCS", [("i32", 316)], cls="Terraria.NPC")
    s.rng_state(tag)
    for index in range(3):
        for field in ("type", "X", "Y", "damage", "timeToLive"):
            player_reg(s)
            regf(s, "hitTile")
            regf(s, "data")
            regidx(s, index)
            regf(s, field)
            regstr(s, f"{tag}.hit{index}.{field}")


def capture(host, style, target, seed, daytime=True, cap=0):
    is_old = style == "saved"
    if is_old:
        record = json.loads(old_record.read_text())
        old_sign, = record["signs"]
        x, y = old_sign["x"], old_sign["y"]
        style_number = record["after"]["tiles"][0]["frameX"] // 36
        saved_copy = root / "desktop-played-copy.wld"
        shutil.copyfile(old_source, saved_copy)
        digest = hashlib.sha256(old_source.read_bytes()).hexdigest()
        assert hashlib.sha256(saved_copy.read_bytes()).hexdigest() == digest
        source = saved_copy
    else:
        x, y = STAND, FLOOR - 2
        style_number = int(style)
        source = root.parent / "arena.wld"
    box = (x - 2, y - 2, x + 3, y + 3)
    s = CStream()
    setup_native(s, [(0, 3509, 1)], x - 2, y + 2, str(source))
    if not is_old:
        arena(s)
        grave_tiles(s, x, y, style_number)
        sign(s, "allocated", x, y, True)
        call(s, "setText", "TextSign", [("i32", 0), ("str", "Mining Probe\nNovember 17, 2026")],
             result=None, cls="Terraria.Sign")
    else:
        for index in range(200):
            npc_reg(s, index)
            regsetf(s, "active", "bool", False)
    for index in range(cap):
        npc_reg(s, index)
        regsetf(s, "active", "bool", True)
        regsetf(s, "type", "i32", 316)
    s.setf("Main", "dayTime", "bool", daytime)
    s.setf("Main", "gameMenu", "bool", True)
    s.setf("Main", "screenPosition", "vec2", (0, 0))
    s.clear_items()
    sign(s, "initialSign", x, y)
    sf2reg(s, "Terraria.Main", "sign")
    regidx(s, 0)
    regf(s, "text")
    regstr(s, "initialText")
    dx, dy = offsets[target]
    tx, ty = x + dx, y + dy
    # Dirt takes two strikes; the old save has stone supports.
    strikes = 2 if dy == 2 and not is_old else 3
    s.swap("UpdatePlayers")
    s.seed(seed)
    snapshot(s, "phase0", box)
    for i in range(1, strikes + 1):
        s.callm2(f"pick{i}", "player", "PickTile",
                 [("i32", tx), ("i32", ty), ("i32", 35), ("i32", -1)])
        snapshot(s, f"phase{i}", box)
        if i < strikes:
            sign(s, f"sign{i}", x, y)
    # Restore just the four tile records so that ReadSign(false) tests the
    # actual slot without its side-effect of deleting a stale sign.
    grave_tiles(s, x, y, style_number)
    sign(s, "slotAfter", x, y)
    label = f"style-{style}-{target}-seed{seed}-{'day' if daytime else 'night'}-cap{cap}"
    (root / f"{label}.save/Players").mkdir(parents=True, exist_ok=True)
    binary, log, ok = run_host(str(host), OSX, str(root), label, s.end(), check=False)
    (root / f"{label}.trace.txt").write_text(log)
    if not ok:
        raise RuntimeError(log[-4000:])
    decoded = s.decode(binary)
    raw = dict(decoded)
    streams = collect_rng(decoded)
    snapshots = []
    cursor = 0
    for i, state in enumerate(streams):
        tag = f"phase{i}"
        draws, cursor = draws_between(cursor, streams[i - 1], state) if i else (0, 0)
        tiles = cells2(raw[tag+".cells"], *box)
        snapshots.append(dict(tiles=[dict(x=cx, y=cy, **tile) for (cx, cy), tile in tiles.items()],
                              draws=draws, rng=state, cursor=cursor, ghosts=raw[tag+".ghosts"]["ret"],
                              items=[dict(item, **result_fields(raw, f"{tag}.item{item['slot']}", ITEM))
                                     for item in raw[tag+".items"]],
                              hit=[{field: int(raw[f"{tag}.hit{index}.{field}"]["ret"])
                                    for field in ("X", "Y", "damage", "timeToLive")}
                                   for index in range(3) if int(raw[f"{tag}.hit{index}.type"]["ret"])]))
    order = []
    lines = log.splitlines()
    markers = {str(marker): event for marker, event in events.items()}
    for index, line in enumerate(lines):
        if line in markers:
            method, arity = markers[line]
            order.append([method, *map(int, lines[index + 1:index + 1 + arity])])
    stack_events = re.split(r"(?m)^  at Terraria\.Utilities\.UnifiedRandom\.InternalSample .*?$", log)[1:]
    calls = []
    for event in stack_events:
        stack = [name for name in re.findall(r"(?m)^  at Terraria\.([^ (]+)", event)
                 if not name.startswith("Utilities.UnifiedRandom.")]
        if "Player.PickTile" in stack:
            calls.append(stack)
    assert len(calls) == sum(row["draws"] for row in snapshots)
    data = dict(label=label, seed=seed, day=daytime, ghostCap=cap, style=style_number,
                origin=[x, y], target=[tx, ty], signBefore=raw["initialSign"]["ret"],
                inscription=raw["initialText"]["ret"],
                signDuring=[raw[f"sign{i}"]["ret"] for i in range(1, strikes)],
                signAfter=raw["slotAfter"]["ret"], order=order, calls=calls, snapshots=snapshots)
    if is_old:
        assert hashlib.sha256(old_source.read_bytes()).hexdigest() == digest
        data["sourceSHA256"] = digest
    (root / f"{label}.json").write_text(json.dumps(data, ensure_ascii=False))
    print(label, "hits", [row["hit"] for row in snapshots], "draws", [row["draws"] for row in snapshots],
          "items", [(drop["type"], drop["position"]) for drop in snapshots[-1]["items"]],
          "sign", data["signBefore"], data["signDuring"], data["signAfter"],
          "ghosts", snapshots[-1]["ghosts"], flush=True)
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--style", choices=("0", "2", "8", "saved"))
    parser.add_argument("--target", choices=offsets, default="tl")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--night", action="store_true")
    parser.add_argument("--cap", type=int, choices=(0, 1, 2), default=0)
    parser.add_argument("--ghost-matrix", action="store_true")
    args = parser.parse_args()
    host = trace.trace_host()
    instrument_host(host)
    if args.style:
        capture(host, args.style, args.target, args.seed, not args.night, args.cap)
    elif args.ghost_matrix:
        for style, daytime, cap in (("0", True, 0), ("0", False, 0), ("0", True, 1),
                                   ("0", True, 2), ("8", True, 0)):
            capture(host, style, "tl", 4, daytime, cap)
        capture(host, "0", "left", 4)
        capture(host, "0", "right", 35)
    else:
        for style, target in itertools.product(("2", "8", "saved"), offsets):
            capture(host, style, target, args.seed)
