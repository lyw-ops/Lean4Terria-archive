#!/usr/bin/env python3
"""Retain the saved Old Man and Guide through natural spawning in the seed-42 world."""
from collections import Counter
import argparse
import json
from pathlib import Path
import re
import shutil
import struct
import sys

sys.dont_write_bytecode = True
root = Path(__file__).resolve().parent
probe = root.parents[1] / "original-forest-spawn/1.4.5.8/probe"
sys.path[:0] = [str(probe), str(probe / "tools")]
from cil_probe import Assembly, T_METHOD, T_TYPEREF, find_method
from fullworld import GUC0, LOAD_SEED
from droplib import client_init
from craftlib import sets
from forestlib import CStream, WHO, bstr, cells2, npc_reg, player_reg, regf, regidx, regstr, regval, rng_capture, sf2reg
from placelib import draws_between
from plrlib import OSX, run_host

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
GRAVE_BOX = (2102, 304, 2106, 308)
BOXES = [(2085, 289, 2129, 334), (3502, 177, 3533, 225)]
MARK = -140011
MARK_MAX = -140012
MARK_RANGE = -140013
RESOURCES = Path("Probe.app/Contents/Resources")
TRACKED_SLOTS = 10


def make_host(allow_player_hurt=False):
    native = probe / "host"
    private = root / "host"
    if not private.exists():
        shutil.copytree(native, private, symlinks=True)
    original = native / RESOURCES / "TerrariaServer.exe"
    target = private / RESOURCES / "TerrariaServer.exe"
    if target.is_symlink():
        target.unlink()
    asm = Assembly(original)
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
    patch("Terraria.NPC", "UpdateNPC", player_guard(bytes([0x03, 0x1E, 0x2F, len(logs)]) + logs))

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
    if allow_player_hurt:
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
    target.write_bytes(data)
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


def build(frames, allow_player_hurt=False, projectiles=False, projectile_slots=1):
    source = probe / "source/seed42_small.wld"
    world = root / "seed42-small-copy.wld"
    shutil.copyfile(source, world)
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
        player(s, prefix + ".P", allow_player_hurt)
        if allow_player_hurt:
            rng_capture(s, prefix + ".playerRng.")
        s.swap("SpawnNPCs")
        s.callm("spawnPhase", "maininst", "UpdateWorld_SpawnNPCs", [])
        s.swap("SpawnNPC")
        rng_capture(s, prefix + ".spawn.")
        watch_slots(s, prefix + ".S")
        if not allow_player_hurt:
            s.setf("player", "immune", "bool", True)
            s.setf("player", "immuneTime", "i32", 60)
        s.swap("UpdateNPCs")
        s.callm("npcPhase", "maininst", "UpdateWorld_NPCs", [])
        if allow_player_hurt and frame == 4786:
            sf2reg(s, "Terraria.GameContent.UI.EmoteBubble", "byID")
            s.callm2("bubble", "reg", "get_Item", [("i32", 0)], ret="reg")
            for key in ("emote", "lifeTime", "lifeTimeStart"):
                regf(s, key)
                regval(s, "bubble." + key, "i32")
                sf2reg(s, "Terraria.GameContent.UI.EmoteBubble", "byID")
                s.callm2("bubble.reload." + key, "reg", "get_Item", [("i32", 0)], ret="reg")
        rng_capture(s, prefix + ".npc.")
        residents(s, prefix + ".N")
        watch_slots(s, prefix + ".Npresence")
        for i in range(TRACKED_SLOTS):
            sf2reg(s, "Terraria.NPC", "spawnSlotProtected")
            regidx(s, i)
            regval(s, f"{prefix}.protection{i}", "i32")
        snapshot(s, prefix + ".bunny", lambda stream: npc_reg(stream, 2), BUNNY)
        for i in range(4):
            npc_reg(s, 2); regf(s, "ai"); regidx(s, i); regval(s, f"{prefix}.bunny.ai{i}", "f32")
        npc_reg(s, 2); regf(s, "frame"); regf(s, "Y"); regval(s, prefix + ".bunny.frameY", "i32")
        snapshot(s, prefix + ".NP", player_reg, {"nearbyActiveNPCs": "f32"})
        if projectiles:
            s.swap("UpdateProjectiles")
            s.callm("projectilePhase", "maininst", "UpdateWorld_Projectiles", [])
            if frame >= 5800:
                for slot in range(projectile_slots):
                    label = prefix + (".arrow" if slot == 0 else f".projectile{slot}")
                    def projectile_reg(stream):
                        sf2reg(stream, "Terraria.Main", "projectile")
                        regidx(stream, slot)
                    snapshot(s, label, projectile_reg, ARROW)
                    projectile_reg(s); regf(s, "ai"); regidx(s, 0); regval(s, label + ".age", "f32")
                rng_capture(s, prefix + ".projectileRng.")
                for slot in range(TRACKED_SLOTS):
                    snapshot(s, f"{prefix}.J.npc{slot}", lambda stream: npc_reg(stream, slot),
                             PROJECTILE_NPC)
                if frame >= 6398:
                    s.dump2(prefix + ".Jtiles", *GRAVE_BOX)
        s.swap("UpdateTime")
        s.callm("timePhase", "maininst", "UpdateWorld_Time", [])
        rng_capture(s, prefix + ".time.")
        scan(s, prefix)
    return s


def object_at(flat, label, fields):
    return {name: flat[f"{label}.{name}"] for name in fields}


def after_stage(log, frames):
    rows = [dict(draws={}, rolls={}) for _ in range(frames)]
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


def capture(frames, name="guide", allow_player_hurt=False, projectiles=False, projectile_slots=1):
    private = make_host(allow_player_hurt)
    s = build(frames, allow_player_hurt, projectiles, projectile_slots)
    (root / f"{name}.save/Players").mkdir(parents=True, exist_ok=True)
    binary, log, ok = run_host(str(private), OSX, str(root), name, s.end(), check=False)
    (root / "guide.trace.txt").write_text(log)
    if not ok:
        raise RuntimeError(log[-5000:])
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
                    **{key: [flat[f"{p}.{key}{j}"] for j in range(4)] for key in ("ai", "localAI")})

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
        if allow_player_hurt:
            row["player"].update(object_at(flat, p + ".P", PLAYER_HEALTH))
            row["playerRng"] = rng(p + ".playerRng")
        row["townAfterScan"] = flat[p + ".town"]
        row["nearbyAfterNPCs"] = flat[p + ".NP.nearbyActiveNPCs"]
        row["protection"] = [flat[f"{p}.protection{i}"] for i in range(TRACKED_SLOTS)]
        for stage in ("S", "Npresence"):
            row[stage] = [object_at(flat, f"{p}.{stage}.npc{slot}", PRESENCE) for slot in range(TRACKED_SLOTS)]
        row["timeRng"] = rng(p + ".time")
        row["bunny"] = object_at(flat, p + ".bunny", BUNNY)
        row["bunny"]["frameY"] = flat[p + ".bunny.frameY"]
        row["bunny"]["ai"] = [flat[f"{p}.bunny.ai{i}"] for i in range(4)]
        row["residents"] = [resident(p + ".N", slot) for slot in (0, 1)]
        if projectiles and frame >= 5800:
            row["arrow"] = dict(object_at(flat, p + ".arrow", ARROW), age=flat[p + ".arrow.age"])
            if projectile_slots > 1:
                row["projectiles"] = [row["arrow"]] + [
                    dict(object_at(flat, f"{p}.projectile{slot}", ARROW), age=flat[f"{p}.projectile{slot}.age"])
                    for slot in range(1, projectile_slots)]
            row["projectileRng"] = rng(p + ".projectileRng")
            row["projectileNpc"] = [object_at(flat, f"{p}.J.npc{slot}", PROJECTILE_NPC)
                                    for slot in range(TRACKED_SLOTS)]
            if p + ".Jtiles" in flat:
                row["projectileTiles"] = [[x, y, t["type"] if t["active"] else -1, t["frameX"], t["frameY"]]
                    for (x, y), t in cells2(flat[p + ".Jtiles"], *GRAVE_BOX).items()]
        row["spawns"] = [[slot, value["netID"]] for slot, value in enumerate(row["S"])
                         if value["active"] and previous_slots.get(slot) != value["netID"]]
        previous_slots = {slot: value["netID"] for slot, value in enumerate(row["Npresence"]) if value["active"]}
        if "projectileNpc" in row:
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
    if "bubble.emote" in flat:
        result["firstBubble"] = {name: flat["bubble." + name] for name in ("emote", "lifeTime", "lifeTimeStart")}
    (root / f"{name}.json").write_text(json.dumps(result, separators=(",", ":")))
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
    parser = argparse.ArgumentParser()
    parser.add_argument("--frames", type=int, default=534)
    parser.add_argument("--name", default="guide")
    parser.add_argument("--allow-player-hurt", action="store_true")
    parser.add_argument("--projectiles", action="store_true")
    parser.add_argument("--projectile-slots", type=int, choices=range(1, 9), default=1)
    opts = parser.parse_args()
    capture(opts.frames, opts.name, opts.allow_player_hurt, opts.projectiles, opts.projectile_slots)
