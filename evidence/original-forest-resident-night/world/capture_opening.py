#!/usr/bin/env python3
"""Capture full NPC phases across the original world clock transitions on seed 42."""
from collections import Counter
import argparse
import json
from pathlib import Path
import re
import struct
import sys

sys.dont_write_bytecode = True
root = Path(__file__).resolve().parent
probe = root / "probe"
sys.path[:0] = [str(root), str(probe), str(probe / "tools")]
from cil_probe import Assembly, T_METHOD, T_TYPEREF, find_method
from fullworld import GUC0, LOAD_SEED
from droplib import client_init
from craftlib import sets
from forestlib import CStream, WHO, bstr, cells2, npc_reg, player_reg, regf, regidx, regstr, regval, rng_capture, sf2reg
from placelib import draws_between
from safeio import TEMPLATE, WORLD, copy_tree, exclusive, native_process, private_run, regular, sha
from wld_probe import R, parse_file_header, parse_world_header

NPC = dict(active="bool", townNPC="bool", friendly="bool", type="i32", netID="i32", whoAmI="i32",
           position="vec2", velocity="vec2", oldVelocity="vec2", width="i32", height="i32",
           aiStyle="i32", target="i32", direction="i32", directionY="i32", spriteDirection="i32",
           gfxOffY="f32", rotation="f32", collideX="bool", collideY="bool", wet="bool",
           life="i32", lifeMax="i32", damage="i32", defense="i32", timeLeft="i32", npcSlots="f32",
           homeless="bool", homeTileX="i32", homeTileY="i32", homelessDespawn="bool", stepSpeed="f32",
           frameCounter="f64", stairFall="bool", oldPosition="vec2")
BUNNY = dict(position="vec2", velocity="vec2", direction="i32", directionY="i32", spriteDirection="i32",
             timeLeft="i32", active="bool", wet="bool", wetCount="u8", collideX="bool", collideY="bool")
PLAYER = dict(active="bool", position="vec2", velocity="vec2", width="i32", height="i32",
              nearbyActiveNPCs="f32", afkCounter="i32")
PLAYER_HEALTH = dict(statLife="i32", immune="bool", immuneTime="i32", dead="bool", statMana="i32",
                     statManaMax2="i32", manaRegen="i32", manaRegenCount="i32")
PRESENCE = dict(active="bool", type="i32", netID="i32", townNPC="bool", position="vec2",
                width="i32", height="i32")
ARROW = dict(active="bool", type="i32", position="vec2", oldPosition="vec2", velocity="vec2",
             timeLeft="i32", penetrate="i32", rotation="f32", direction="i32", oldDirection="i32",
             owner="i32", damage="i32", knockBack="f32", npcProj="bool", noDropItem="bool")
PROJECTILE_NPC = dict(position="vec2", velocity="vec2", active="bool", life="i32", justHit="bool")
BOXES = [(2085, 289, 2129, 334), (3502, 177, 3533, 225)]
MARK = -140011
MARK_MAX = -140012
MARK_RANGE = -140013
MARK_REST = -140014
RESOURCES = Path("Probe.app/Contents/Resources")
TRACKED_SLOTS = 10
MAX_NPC_SLOTS = 200
CLOCK = dict(time="f64", dayTime="bool", moonPhase="i32",
             raining="bool", bloodMoon="bool", eclipse="bool", slimeRain="bool", invasionType="i32")
PHASES = {"dusk": (53968.0, True, 380), "dawn": (32368.0, False, 120)}
SEED42_SHA = "910d73d83b327cd8c012101b4f0e87ef6a5542c0636d3040e95b9b6222d75652"


def parse_world(data):
    reader = R(data)
    fmt = parse_file_header(reader)
    assert reader.p == fmt["section_offsets_raw"][0]
    header, offsets = parse_world_header(reader)
    assert reader.p == fmt["section_offsets_raw"][1]
    return fmt, header, offsets


def prepare_world(run, phase, source_digest):
    assert source_digest == SEED42_SHA
    original = regular(WORLD).read_bytes()
    fmt, header, off = parse_world(original)
    assert header["seedText"] == "42" and header["gameMode"] == 0
    time, day, _ = PHASES[phase]
    at = off["time"]
    assert off["dayTime"] == at + 8
    seeded = original[:at] + struct.pack("<dB", time, day) + original[at + 9:]
    saved, expected = parse_world(seeded)[1], dict(header, time=time, dayTime=day)
    assert saved == expected
    target = run / "seed42.wld"
    exclusive(target, seeded)
    meta = dict(phase=phase, seedText=saved["seedText"], gameMode=saved["gameMode"],
                formatVersion=fmt["version"], uniqueId=saved["uniqueId"],
                onlyHeaderFields=["time", "dayTime"], offsets={key: off[key] for key in ("time", "dayTime")},
                time=saved["time"], dayTime=saved["dayTime"], moonPhase=saved["moonPhase"],
                sourceSha256=source_digest, fixtureSha256=sha(target))
    return target, meta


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

    stack = (b"\x16\x16" + op(0x73, 0x0A001493) + op(0x6F, 0x0A000041) + op(0x28, 0x0A00017B))
    stack = player_guard(stack)
    patch("Terraria.Utilities.UnifiedRandom", "InternalSample",
          op(0x7E, 0x040004BB) + bytes([0x02, 0x33, len(stack)]) + stack)
    logs = print_int(b"\x20" + struct.pack("<i", MARK)) + print_int(b"\x03")
    patch("Terraria.NPC", "UpdateNPC", player_guard(logs))

    # Observe the coordinates supplied by the natural AI, without making any
    # extra AI calls or changing the method's result.
    rest = print_int(b"\x20" + struct.pack("<i", MARK_REST))
    for opcode in (b"\x03", b"\x04", b"\x05", b"\x0e\x04"):
        rest += print_int(opcode)
    patch("Terraria.NPC", "AI_007_TownEntities_IsInAGoodRestingSpot", player_guard(rest))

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


def residents(s, label, load=False):
    for slot in (0, 1):
        prefix = f"{label}.npc{slot}"
        snapshot(s, prefix, lambda stream: npc_reg(stream, slot), NPC)
        for name in ("ai", "localAI"):
            for j in range(4):
                npc_reg(s, slot)
                regf(s, name)
                regidx(s, j)
                regval(s, f"{prefix}.{name}{j}", "f32")
        npc_reg(s, slot)
        regf(s, "frame")
        regf(s, "Y")
        regval(s, prefix + ".frameY", "i32")
        if load:
            npc_reg(s, slot)
            s.callm2(prefix + ".name", "reg", "get_GivenName", [], ret="str")
            npc_reg(s, slot)
            regf(s, "townNpcVariationIndex")
            regval(s, prefix + ".townNpcVariationIndex", "i32")


def watch_slots(s, label):
    for slot in range(TRACKED_SLOTS):
        snapshot(s, f"{label}.npc{slot}", lambda stream: npc_reg(stream, slot), PRESENCE)


def tail_activity(s, label):
    for slot in range(TRACKED_SLOTS, MAX_NPC_SLOTS):
        npc_reg(s, slot)
        regf(s, "active")
        regval(s, f"{label}.{slot}", "bool")


def scan(s, label):
    player_reg(s)
    s.callm2(label + ".scan", "reg", "UpdateSceneMetrics", [])
    player_reg(s)
    s.callm2(label + ".metrics", "reg", "get_SceneMetrics", [], ret="reg")
    s.callm2(label + ".town", "reg", "get_TownNPCCount", [], ret="i32")


def player(s, label, observe_health=False):
    snapshot(s, label, player_reg, PLAYER | PLAYER_HEALTH if observe_health else PLAYER)
    player_reg(s)
    regf(s, "townNPCs")
    regstr(s, label + ".town")


def clock(s, prefix):
    for name, kind in CLOCK.items():
        s.gets(f"{prefix}.{name}", "Terraria.Main", name, kind)


def camera(s, prefix):
    for name, kind in (("screenPosition", "vec2"), ("screenWidth", "i32"), ("screenHeight", "i32")):
        s.gets(f"{prefix}.{name}", "Terraria.Main", name, kind)


def build(world, frames):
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
    rng_capture(s, "loadAfter.")
    for name in ("stinkBugChance", "butterflyChance"):
        s.gets(name, "Terraria.NPC", name, "i32")
    s.setf("Main", "netMode", "i32", 0)
    client_init(s)
    clock(s, "loadClock")
    residents(s, "load", load=True)
    for kind in (22, 37):
        for owner, member in (("Terraria.Main", "npcFrameCount"), ("Terraria.ID.NPCID+Sets", "ExtraFramesCount"),
                              ("Terraria.ID.NPCID+Sets", "FaceEmote")):
            sf2reg(s, owner, member)
            regidx(s, kind)
            regval(s, f"animation.{kind}.{member}", "i32")
    s.new_player()
    s.register(WHO)
    s.setf("player", "active", "bool", True)
    player(s, "preSpawn")
    s.spawn(1)
    s.setf("Main", "myPlayer", "i32", WHO)
    scan(s, "start")
    player_reg(s)
    s.callm2("initBiomes", "reg", "UpdateBiomes", [])
    player(s, "spawned")
    camera(s, "camera")
    for dim in ("sWidth", "sHeight"):
        s.callm2("camera." + dim, "static", "get_" + dim, [], ret="i32", static_type="Terraria.NPC")
    for i, box in enumerate(BOXES):
        s.dump2(f"terrain{i}", *box)
    s.swap("SpawnNPC")
    rng_capture(s, "spawnInitial.")
    s.swap("UpdateNPCs")
    rng_capture(s, "npcInitial.")
    sf2reg(s, "Terraria.Main", "_gameUpdateCount")
    regstr(s, "count0")
    for frame in range(1, frames + 1):
        prefix = f"f{frame}"
        s.callstatic("Terraria.NPC", "UpdateProtectedSpawnSlots")
        s.b += (bytes([84]) + bstr("Terraria.Main, TerrariaServer") + bstr("_gameUpdateCount")
                + struct.pack("<I", GUC0 + frame))
        s.swap("UpdatePlayers")
        s.calli("Update", WHO)
        player(s, prefix + ".P", observe_health=True)
        rng_capture(s, prefix + ".playerRng.")
        s.swap("SpawnNPCs")
        s.callm("spawnPhase", "maininst", "UpdateWorld_SpawnNPCs", [])
        s.swap("SpawnNPC")
        rng_capture(s, prefix + ".spawn.")
        watch_slots(s, prefix + ".S")
        tail_activity(s, prefix + ".S.tail")
        clock(s, prefix + ".clockBefore")
        camera(s, prefix + ".camera")
        residents(s, prefix + ".npcBefore")
        s.swap("UpdateNPCs")
        s.callm("npcPhase", "maininst", "UpdateWorld_NPCs", [])
        rng_capture(s, prefix + ".npc.")
        residents(s, prefix + ".N")
        watch_slots(s, prefix + ".Npresence")
        tail_activity(s, prefix + ".Npresence.tail")
        for i in range(TRACKED_SLOTS):
            sf2reg(s, "Terraria.NPC", "spawnSlotProtected")
            regidx(s, i)
            regval(s, f"{prefix}.protection{i}", "i32")
        snapshot(s, prefix + ".bunny", lambda stream: npc_reg(stream, 2), BUNNY)
        for i in range(4):
            npc_reg(s, 2); regf(s, "ai"); regidx(s, i); regval(s, f"{prefix}.bunny.ai{i}", "f32")
        npc_reg(s, 2); regf(s, "frame"); regf(s, "Y"); regval(s, prefix + ".bunny.frameY", "i32")
        snapshot(s, prefix + ".NP", player_reg, {"nearbyActiveNPCs": "f32"})
        s.swap("UpdateProjectiles")
        s.callm("projectilePhase", "maininst", "UpdateWorld_Projectiles", [])
        def projectile_reg(stream):
            sf2reg(stream, "Terraria.Main", "projectile")
            regidx(stream, 0)
        snapshot(s, prefix + ".arrow", projectile_reg, ARROW)
        projectile_reg(s); regf(s, "ai"); regidx(s, 0); regval(s, prefix + ".arrow.age", "f32")
        rng_capture(s, prefix + ".projectileRng.")
        for slot in range(TRACKED_SLOTS):
            snapshot(s, f"{prefix}.J.npc{slot}", lambda stream: npc_reg(stream, slot), PROJECTILE_NPC)
        s.swap("UpdateTime")
        if frame == 1:
            rng_capture(s, "timeInitial.")
        s.callm("timePhase", "maininst", "UpdateWorld_Time", [])
        rng_capture(s, prefix + ".time.")
        clock(s, prefix + ".clockAfter")
        scan(s, prefix)
    return s


def object_at(flat, label, fields):
    return {name: flat[f"{label}.{name}"] for name in fields}


def after_stage(log, frames):
    rows = [dict(draws={}, rolls={}, restingSpotChecks={}) for _ in range(frames)]
    frame = 0
    slot = -1
    last_resident = None
    lines = log.splitlines()
    for k, line in enumerate(lines):
        if line == str(MARK):
            slot = int(lines[k + 1])
            if slot == 0:
                frame += 1
            continue
        if line == str(MARK_REST):
            assert 0 < frame <= frames and 0 <= slot < MAX_NPC_SLOTS, (frame, slot)
            here_x, here_y, rest_x, rest_y = map(int, lines[k+1:k+5])
            rows[frame - 1]["restingSpotChecks"].setdefault(str(slot), []).append(
                {"here": [here_x, here_y], "rest": [rest_x, rest_y]})
            continue
        if line in (str(MARK_MAX), str(MARK_RANGE)) and last_resident is not None:
            row, who = last_resident
            bounds = ([0, *map(int, lines[k+1:k+3])] if line == str(MARK_MAX)
                      else list(map(int, lines[k+1:k+4])))
            row["rolls"].setdefault(who, []).append(bounds)
            last_resident = None
            continue
        if not line.startswith("  at Terraria.Utilities.UnifiedRandom.InternalSample"):
            continue
        last_resident = None
        stack = []
        for offset in range(k + 1, len(lines)):
            name = lines[offset]
            if not name.startswith("  at "):
                break
            stack.append(name)
        if not any("Terraria.NPC.UpdateNPC (System.Int32" in name for name in stack):
            continue
        assert 0 < frame <= frames
        caller = [x.strip() for x in stack if not x.startswith("  at Terraria.Utilities.UnifiedRandom.")]
        rows[frame - 1]["draws"].setdefault(str(slot), []).append(caller[:6])
        last_resident = rows[frame - 1], str(slot)
    assert frame == frames, (frame, frames)
    return rows


def capture(run, world, meta, frames):
    private = make_host(run)
    s = build(world, frames)
    binary, log = native_process(private, run, s.end())
    if sha(world) != meta["fixtureSha256"]:
        raise RuntimeError("native process overwrote the fixture world")
    flat = {k: v["ret"] if isinstance(v, dict) and "ret" in v else v for k, v in s.decode(binary)}
    assert int(flat["count0"]) == GUC0

    def rng(label):
        return [flat[f"{label}.rng{i}"] for i in range(56)]

    def resident(label, slot, load=False):
        p = f"{label}.npc{slot}"
        fields = dict(NPC, frameY="i32")
        if load:
            fields.update(name="str", townNpcVariationIndex="i32")
        return dict(object_at(flat, p, fields),
                    **{key: [flat[f"{p}.{key}{j}"] for j in range(4)] for key in ("ai", "localAI")},
                    sitting=flat[f"{p}.ai0"] == 0x40a00000)

    streams = {"spawn": rng("spawnInitial"), "npc": rng("npcInitial")}
    cursor = dict(spawn=0, npc=0)
    details = after_stage(log, frames)
    first_green = None
    previous_slots = {0: 37, 1: 22}
    for frame in range(1, frames + 1):
        p = f"f{frame}"
        row = details[frame - 1]
        for stage in ("spawn", "npc"):
            current = rng(p + "." + stage)
            draws, cursor[stage] = draws_between(cursor[stage], streams[stage], current)
            assert draws is not None
            streams[stage] = current
            row[stage] = dict(draws=draws, index=cursor[stage], rng=current)
        row["player"] = object_at(flat, p + ".P", dict(PLAYER, town="str"))
        row["player"].update(object_at(flat, p + ".P", PLAYER_HEALTH))
        row["playerRng"] = rng(p + ".playerRng")
        row["townAfterScan"] = flat[p + ".town"]
        row["nearbyAfterNPCs"] = flat[p + ".NP.nearbyActiveNPCs"]
        row["protection"] = [flat[f"{p}.protection{i}"] for i in range(TRACKED_SLOTS)]
        for stage in ("S", "Npresence"):
            row[stage] = [object_at(flat, f"{p}.{stage}.npc{slot}", PRESENCE) for slot in range(TRACKED_SLOTS)]
        row["activeBeyondTracked"] = {
            stage: [slot for slot in range(TRACKED_SLOTS, MAX_NPC_SLOTS)
                    if flat[f"{p}.{stage}.tail.{slot}"]]
            for stage in ("S", "Npresence")
        }
        row["timeRng"] = rng(p + ".time")
        row["tick"] = frame
        row["gameUpdateCount"] = GUC0 + frame
        row["clockBefore"] = object_at(flat, p + ".clockBefore", CLOCK)
        row["clockAfter"] = object_at(flat, p + ".clockAfter", CLOCK)
        row["camera"] = object_at(flat, p + ".camera", ("screenPosition", "screenWidth", "screenHeight"))
        row["residentsBefore"] = [resident(p + ".npcBefore", slot) for slot in (0, 1)]
        row["bunny"] = object_at(flat, p + ".bunny", BUNNY)
        row["bunny"]["frameY"] = flat[p + ".bunny.frameY"]
        row["bunny"]["ai"] = [flat[f"{p}.bunny.ai{i}"] for i in range(4)]
        row["residents"] = [resident(p + ".N", slot) for slot in (0, 1)]
        row["arrow"] = dict(object_at(flat, p + ".arrow", ARROW), age=flat[p + ".arrow.age"])
        row["projectileRng"] = rng(p + ".projectileRng")
        row["projectileNpc"] = [object_at(flat, f"{p}.J.npc{slot}", PROJECTILE_NPC)
                                for slot in range(TRACKED_SLOTS)]
        row["spawns"] = [[slot, value["netID"]] for slot, value in enumerate(row["S"])
                         if value["active"] and previous_slots.get(slot) != value["netID"]]
        previous_slots = {slot: value["netID"] for slot, value in enumerate(row["Npresence"]) if value["active"]}
        previous_slots = {slot: netid for slot, netid in previous_slots.items()
                          if row["projectileNpc"][slot]["active"]}
        if first_green is None and any(kind == -3 for _, kind in row["spawns"]):
            first_green = frame
        assert row["npc"]["draws"] >= sum(map(len, row["draws"].values()))
    tiles = []
    for i, box in enumerate(BOXES):
        tiles.append(dict(box=box, cells=[[t["type"] if t["active"] else -1, t["slope"], t["half"],
                                           t["inActive"], t["liquidType"], t["liquid"], t["wall"]]
                                          for t in cells2(flat[f"terrain{i}"], *box).values()]))
    animation = {str(kind): [flat[f"animation.{kind}.{member}"]
                             for member in ("npcFrameCount", "ExtraFramesCount")]
                 for kind in (22, 37)}
    result = dict(animation=animation, load=[resident("load", slot, True) for slot in (0, 1)],
                  player=object_at(flat, "spawned", dict(PLAYER, town="str")),
                  preSpawn=object_at(flat, "preSpawn", dict(PLAYER, town="str")),
                  initialTown=flat["start.town"], spawnInitial=rng("spawnInitial"), npcInitial=rng("npcInitial"),
                  tiles=tiles, firstGreen=first_green, frames=details,
                  loadAfter=rng("loadAfter"), loadSeed=LOAD_SEED,
                  stinkBugChance=flat["stinkBugChance"], butterflyChance=flat["butterflyChance"])
    result["faceEmote"] = {str(kind): flat[f"animation.{kind}.FaceEmote"] for kind in (22, 37)}
    result.update(fixture=meta, initialGameUpdateCount=GUC0, timeInitial=rng("timeInitial"),
                  originalClock=object_at(flat, "loadClock", CLOCK),
                  camera=object_at(flat, "camera", ("screenPosition", "screenWidth", "screenHeight", "sWidth", "sHeight")))
    for field in ("time", "dayTime", "moonPhase"):
        assert result["originalClock"][field] == meta[field], (field, result["originalClock"], meta)
    assert details[0]["clockBefore"] == result["originalClock"]
    assert all(left["clockAfter"] == right["clockBefore"] for left, right in zip(details, details[1:]))
    assert all(row["residents"][slot]["type"] == kind and row["residents"][slot]["active"]
               for row in details for slot, kind in ((0, 37), (1, 22)))
    exclusive(run / "native.json", json.dumps(result, separators=(",", ":")).encode())
    print("run", run, flush=True)
    print("clock edges", [(row["tick"], row["clockBefore"], row["clockAfter"])
                          for row in details if row["clockBefore"]["dayTime"] != row["clockAfter"]["dayTime"]])
    print("native animation counts (total, extra)", animation)
    print("seed 42 saved residents", [(r["whoAmI"], r["type"], r["name"]) for r in result["load"]])
    print("spawned player", result["player"]["position"], "initial towns", result["initialTown"])
    print("first green slime", first_green, "spawn events", [(i+1,r["spawns"]) for i,r in enumerate(details) if r["spawns"]])
    for slot in (0,1):
        callers = Counter(stack[0].split(" (",1)[0] for row in details for stack in row["draws"].get(str(slot), []))
        print(f"slot {slot} NPC-phase calls", callers)
    print("missing from actor attribution", sum(row["npc"]["draws"] - sum(map(len,row["draws"].values())) for row in details))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--phase", choices=PHASES, required=True)
    parser.add_argument("--frames", type=int)
    opts = parser.parse_args()
    frames = opts.frames if opts.frames is not None else PHASES[opts.phase][2]
    if frames <= 0:
        parser.error("--frames must be positive")
    with private_run(opts.phase) as (run, digests):
        print("capturing in", run, flush=True)
        world, meta = prepare_world(run, opts.phase, digests[str(WORLD)])
        capture(run, world, meta, frames)
