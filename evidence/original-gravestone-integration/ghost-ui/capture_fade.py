#!/usr/bin/env python3
"""Terraria 1.4.5.8 Ghost spawning, with actual Next(min,max) results."""
import argparse
import json
import math
import struct
import sys
from pathlib import Path

sys.dont_write_bytecode = True
root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parents[1] / "original-player-death/mining"))
from capture_mining import arena, call, fields, grave_tiles, result_fields, sign, trace
from cil_probe import Assembly, T_METHOD, T_TYPEREF, find_method
from framelib import cells2
from melee_capture import CStream, FLOOR, STAND, collect_rng, draws_between, setup_native
from meleelib import npc_reg, player_reg, regf, regidx, regsetf, regval, sf2reg, spawn_npc, unpack
from plrlib import OSX, run_host

trace.root = root
state = dict(active="bool", type="i32", netID="i32", whoAmI="i32", position="vec2",
             velocity="vec2", direction="i32", directionY="i32", spriteDirection="i32", width="i32", height="i32",
             life="i32", lifeMax="i32", damage="i32", defense="i32", knockBackResist="f32",
             target="i32", timeLeft="i32", aiStyle="i32", alpha="i32", scale="f32",
             noGravity="bool", noTileCollide="bool", wet="bool", gfxOffY="f32", rotation="f32")
player_fields = dict(position="vec2", velocity="vec2", width="i32", height="i32")
WALL_COUNT = 367
markers = {-130011: ("draw", 3), -130012: ("space", 2), -130013: ("screen", 2),
           -130014: ("spawn", 4)}


def instrument(host):
    path = host / trace.assembly
    asm = Assembly(path)
    data = bytearray(asm.d)
    int_type, = (0x01000000 | i for i in range(1, asm.rows[T_TYPEREF] + 1)
                 if asm.typeref_name(i) == "System.Int32")
    assert asm.token(0x0A0006CC) == "System.Console::WriteLine(object)"
    assert asm.token(0x04000596) == "Terraria.Main::myPlayer"

    def op(code, operand):
        return bytes([code]) + struct.pack("<I", operand)

    def emit(load):
        return load + op(0x8C, int_type) + op(0x28, 0x0A0006CC)

    def marker(n):
        return emit(b"\x20" + struct.pack("<i", n))

    def on_player(output):
        return op(0x7E, 0x04000596) + bytes([0x17, 0x33, len(output)]) + output

    pe, = struct.unpack_from("<I", data, 60)
    count, = struct.unpack_from("<H", data, pe + 6)
    header = pe + 24 + struct.unpack_from("<H", data, pe + 20)[0] + 40 * (count - 1)
    assert data[header:header + 6] == b".reloc"
    _, base, size, raw = struct.unpack_from("<IIII", data, header + 8)
    va, fa = struct.unpack_from("<II", data, pe + 24 + 32)
    assert len(data) == raw + size

    def patch(namespace, name, transform, rid=None):
        nonlocal size
        (_, _, method, rva), = (m for m in find_method(asm, namespace, name) if rid is None or m[2] == rid)
        p = asm.off(rva)
        flags, depth, length, locals_id = struct.unpack_from("<HHII", data, p)
        assert flags == 0x3013
        il = transform(bytes(data[p+12:p+12+length]))
        offset = (size + 3) & ~3
        data.extend(b"\0" * (raw + offset - len(data)))
        data.extend(struct.pack("<HHII", flags, max(depth, 3), len(il), locals_id) + il)
        size = offset + 12 + len(il)
        row = asm.tbl_off[T_METHOD] + (method - 1) * sum(asm.schema[T_METHOD])
        struct.pack_into("<I", data, row, base + offset)

    def trace_range_return(il):
        output = marker(-130011) + emit(b"\x03") + emit(b"\x04") + emit(b"\x25")
        extra = on_player(output)
        assert len(il) == 0x3f and il[0x21:0x23] == b"\x30\x0d" and il[0x2f] == il[0x3e] == 0x2a
        return il[:0x22] + bytes([0x0d + len(extra)]) + il[0x23:0x2f] + extra + il[0x2f:-1] + extra + il[-1:]

    patch("Terraria.Utilities.UnifiedRandom", "Next", trace_range_return, 5630)
    for ns, name, ident, arity in (("Spawner", "HasTileSpawnSpace", -130012, 2),
                                    ("Spawner", "CheckNotSpawningOnScreen", -130013, 2),
                                    ("Terraria.NPC", "SpawnBoss", -130014, 4)):
        output = marker(ident) + b"".join(emit(bytes([2 + j])) for j in range(arity))
        patch(ns, name, lambda il: on_player(output) + il)
    raw_size = math.ceil(size / fa) * fa
    data.extend(b"\0" * (raw_size - size))
    struct.pack_into("<III", data, header + 8, size, base, raw_size)
    struct.pack_into("<I", data, header + 36, 0x60000060)
    struct.pack_into("<I", data, pe + 24 + 56, math.ceil((base + size) / va) * va)
    path.write_bytes(data)


def data_slots(s, tag, slots):
    for index in slots:
        prefix = f"{tag}.{index}"
        def npc_at(stream):
            npc_reg(stream, index)
        fields(s, prefix, npc_at, state)
        for name in ("ai", "localAI"):
            for j in range(4):
                npc_at(s)
                regf(s, name)
                regidx(s, j)
                regval(s, f"{prefix}.{name}.{j}", "f32")
        for name in ("X", "Y", "Width", "Height"):
            npc_at(s)
            regf(s, "frame")
            regf(s, name)
            regval(s, f"{prefix}.frame.{name}", "i32")
        sf2reg(s, "Terraria.NPC", "spawnSlotProtected")
        regidx(s, index)
        regval(s, prefix + ".protection", "i32")


def decoded_slot(raw, tag, index):
    prefix = f"{tag}.{index}"
    return dict(result_fields(raw, prefix, state),
                **{name: [unpack("f32", raw[f"{prefix}.{name}.{j}"]) for j in range(4)]
                   for name in ("ai", "localAI")},
                frame=[raw[f"{prefix}.frame.{name}"] for name in ("X", "Y", "Width", "Height")],
                protection=raw[prefix + ".protection"])


def pick(s, x, y):
    s.callm2("pick", "player", "PickTile", [("i32", x), ("i32", y), ("i32", 35), ("i32", -1)])


def attempt(host, case, frames=0, dead_at=1):
    s = CStream()
    world = root.parents[1] / "original-player-death/arena.wld"
    x, y, style = STAND, FLOOR - 2, 0
    stand = 18 if case == "edge" else STAND - 2
    shift = (17.75, -11.5) if case in ("moved", "platform") else (0, 0)
    scope = case == "scope"
    setup_native(s, [(0, 3509, 1)], stand, FLOOR, str(world))
    arena(s)
    if case == "edge":
        for tx in range(0, 110):
            for ty in range(239, FLOOR):
                s.tile(dict(x=tx, y=ty, type=0, active=False))
                s.setwall(tx, ty, 0)
            s.tile(dict(x=tx, y=FLOOR, type=0))
    if case == "platform":
        for tx in range(STAND - 88, STAND + 90):
            s.tile(dict(x=tx, y=FLOOR - 16, type=19, frameX=0, frameY=0))
    if case == "base":
        grave_tiles(s, x, y, style)
        sign(s, "sign", x, y, True)
    if case == "occupied":
        for index in (0, 1):
            npc_reg(s, index)
            regsetf(s, "active", "bool", True)
            regsetf(s, "type", "i32", 1)
        # Inactive slot 2 stays protected for the rest of this tick.
        spawn_npc(s, "protect", STAND * 16, FLOOR * 16, 1)
        npc_reg(s, 2)
        regsetf(s, "active", "bool", False)
    px, py = stand * 16 + shift[0], FLOOR * 16 - 42 + shift[1]
    s.setf("player", "position", "vec2", (px, py))
    s.setf("player", "velocity", "vec2", (1.25, -0.5) if case == "moved" else (0, 0))
    s.setf("player", "scope", "bool", scope)
    s.setf("Main", "dayTime", "bool", True)
    s.setf("Main", "gameMenu", "bool", True)
    s.clear_items()
    s.swap("UpdatePlayers")
    s.seed(4)
    s.rng_state("original")
    fields(s, "player", player_reg, player_fields)
    for index in range(WALL_COUNT):
        sf2reg(s, "Terraria.Main", "wallHouse")
        regidx(s, index)
        regval(s, f"wall{index}", "bool")
    growX, growY = (114, 71) if scope else (84, 52)
    box = (max(0, int(px)//16-growX-2), max(0, int(py)//16-growY-3),
           int(px)//16+growX+2, int(py)//16+growY+3)
    s.dump2("grid", *box)
    slots = range(8)
    data_slots(s, "before", slots)
    if case == "base":
        for _ in range(3):
            pick(s, x, y)
    else:
        for i in range(6):
            s.callm2(f"skip{i}", "sfield", "Next", [], static_type="Terraria.Main", static_field="rand")
        s.callm2("spawnGhost", "static", "SpawnOnPlayer",
                 [("i32", 1), ("i32", 316), ("f32", 0), ("f32", 0), ("f32", 0), ("f32", 1)],
                 static_type="Terraria.NPC")
    s.rng_state("final")
    data_slots(s, "final", slots)
    sf2reg(s, "Terraria.Main", "npcFrameCount")
    regidx(s, 316)
    regval(s, "frameCount", "i32")
    if frames:
        s.swap("UpdateNPCs")
        s.seed(81)
        s.rng_state("aiInitial")
    for frame in range(1, frames + 1):
        if frame == dead_at:
            s.setf("player", "dead", "bool", True)
        s.callm("npcUpdate", "maininst", "UpdateWorld_NPCs", [])
        data_slots(s, f"tick{frame}", range(1, 2))
    if frames:
        s.rng_state("aiFinal")
    tag = case + f"-dead-{dead_at}"
    (root / f"{tag}.save/Players").mkdir(parents=True, exist_ok=True)
    binary, log, ok = run_host(str(host), OSX, str(root), tag, s.end(), check=False)
    (root / f"{tag}.trace.txt").write_text(log)
    if not ok:
        raise RuntimeError(log[-4000:])
    decoded = s.decode(binary)
    raw = dict(decoded)
    rngs = collect_rng(decoded)
    draws, cursor = draws_between(0, rngs[0], rngs[1])
    lines = log.splitlines()
    marker_names = {str(i): action for i, action in markers.items()}
    actions = []
    last_stack = []
    for i, line in enumerate(lines):
        if line.startswith("  at Terraria.Utilities.UnifiedRandom.InternalSample"):
            last_stack = []
            for following in lines[i:]:
                if not following.startswith("  at "):
                    break
                last_stack.append(following)
        if line in marker_names:
            label, n = marker_names[line]
            if label != "draw" or any("Terraria.NPC.SpawnOnPlayer" in fn for fn in last_stack):
                actions.append([label, *map(int, lines[i+1:i+1+n])])
    from collections import Counter
    cells = cells2(raw["grid"], *box)
    if case == "base":
        # A copy of the terrain as it was immediately before SpawnOnPlayer.
        # PickTile has already made these four grave cells inactive.
        for tx in (x, x+1):
            for ty in (y, y+1):
                cells[tx,ty]["active"] = False
    compressed = [[tile["type"] if tile["active"] and not tile["inActive"] else -1,
                   tile["wall"], bool(tile["liquid"] and tile["liquidType"] == 1), tile["liquid"]]
                  for tile in cells.values()]
    finals = [decoded_slot(raw, "final", j) for j in slots]
    found = next((slot for slot in finals if slot["active"] and slot["type"] == 316), None)
    result = dict(case=case, seed=4, startSkip=6, scope=scope, player=result_fields(raw, "player", player_fields),
                  box=box, grid=compressed, houseWall=[j for j in range(WALL_COUNT) if raw[f"wall{j}"]],
                  before=[decoded_slot(raw, "before", j) for j in slots], npc=found, actions=actions,
                  originalRng=rngs[0], finalRng=rngs[1], draws=draws, cursor=cursor,
                  deadAt=dead_at, frameCount=raw["frameCount"])
    if frames:
        result["frames"] = [decoded_slot(raw, f"tick{i}", 1) for i in range(1, frames + 1)]
        result["aiRandom"] = dict(seed=81, initial=rngs[2], final=rngs[3],
                                  draws=draws_between(0, rngs[2], rngs[3])[0])
    (root / f"{tag}.json").write_text(json.dumps(result))
    print(tag, "total draws", draws, "actions", Counter(e[0] for e in actions),
          "slot", found and found["whoAmI"], "position", found and found["position"], flush=True)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("cases", nargs="*", choices=["base", "moved", "platform", "edge", "scope", "occupied"])
    parser.add_argument("--ai", type=int, default=0)
    parser.add_argument("--dead-at", type=int, default=1)
    args = parser.parse_args()
    private = trace.trace_host()
    instrument(private)
    for name in args.cases:
        attempt(private, name, args.ai if name == "base" else 0, args.dead_at)
