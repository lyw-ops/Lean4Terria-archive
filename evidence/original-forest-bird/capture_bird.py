#!/usr/bin/env python3
"""Continuously spawn and update Bird 74 and Blue Jay 297 on the original forest terrain."""
import argparse
from collections import Counter
import json
from pathlib import Path
import shutil
import struct
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "original-forest-guide"))
import capture_guide as recorder
from capture_guide import (CStream, WHO, base, bstr, cells2, npc_reg, player_reg, regf, regidx, regval,
                           rng_capture, sf2reg, snapshot, player, scan, after_stage, GUC0, OSX, run_host, draws_between)
from uni import UnifiedRandom

ORIGINAL = ROOT.parent / "forest-desktop-integration/seed43-first-green.wld"
SEED_42 = ROOT.parent / "original-forest-spawn/1.4.5.8/probe/source/seed42_small.wld"
NPC = dict(recorder.NPC, oldPosition="vec2", noGravity="bool", noTileCollide="bool", stairFall="bool",
           soundDelay="i32", justHit="bool", catchableNPCTempImmunityCounter="i32",
           spriteDirection="i32", oldDirection="i32", oldDirectionY="i32", oldTarget="i32",
           netUpdate="bool", scale="f32", knockBackResist="f32")


def actor(s, prefix, slot):
    snapshot(s, prefix, lambda stream: npc_reg(stream, slot), NPC)
    for member in ("ai", "localAI"):
        for i in range(4):
            npc_reg(s, slot)
            regf(s, member)
            regidx(s, i)
            regval(s, f"{prefix}.{member}{i}", "f32")
    npc_reg(s, slot)
    regf(s, "frame")
    regf(s, "Y")
    regval(s, prefix + ".frameY", "i32")
    npc_reg(s, slot)
    regf(s, "frameCounter")
    s.b += bytes([82, 6])
    s.plan.append((prefix + ".frameCounter", "<Q"))


def build(world, first, count, slot, approach):
    s = CStream()
    base(s, world)
    for name, owner in (("activeRangeX", "Terraria.NPC"), ("activeRangeY", "Terraria.NPC"),
                        ("activeTime", "Terraria.NPC"), ("worldSurface", "Terraria.Main")):
        s.gets(name, owner, name, "f64" if name == "worldSurface" else "i32")
    for name in ("sWidth", "sHeight"):
        s.callm2(name, "static", "get_" + name, [], ret="i32", static_type="Terraria.NPC")
    for kind in (74, 297):
        sf2reg(s, "Terraria.Main", "npcFrameCount")
        regidx(s, kind)
        regval(s, f"frameCount{kind}", "i32")
    for i, box in enumerate(BOXES):
        s.dump2(f"tiles{i}", *box)
    s.new_player()
    s.register(WHO)
    s.setf("player", "active", "bool", True)
    s.spawn(1)
    s.setf("Main", "myPlayer", "i32", WHO)
    scan(s, "initial")
    player_reg(s)
    s.callm2("spawnbiomes", "reg", "UpdateBiomes", [])
    for i in range(1, first + count):
        p = f"f{i}"
        s.b += bytes([84]) + bstr("Terraria.Main, TerrariaServer") + bstr("_gameUpdateCount") + struct.pack("<I", GUC0+i)
        if approach and i == first + 8:
            s.setf("player", "position", "vec2", (32430.0, 4705.0) if slot == 3 else (34913.0, 4918.0))
            s.setf("player", "velocity", "vec2", (0.0, 0.0))
        s.swap("UpdatePlayers")
        s.calli("Update", WHO)
        if i >= first:
            player(s, p + ".P")
            s.gets(p + ".time", "Terraria.Main", "time", "f64")
            s.gets(p + ".day", "Terraria.Main", "dayTime", "bool")
        s.swap("SpawnNPCs")
        s.callm("spawn", "maininst", "UpdateWorld_SpawnNPCs", [])
        if i >= first:
            s.swap("SpawnNPC")
            rng_capture(s, p + ".spawn.")
            actor(s, p + ".S", slot)
        s.setf("player", "immune", "bool", True)
        s.setf("player", "immuneTime", "i32", 60)
        s.swap("UpdateNPCs")
        if i >= first - 1:
            rng_capture(s, p + ".before.")
        s.callm("npcs", "maininst", "UpdateWorld_NPCs", [])
        if i >= first:
            actor(s, p + ".N", slot)
            rng_capture(s, p + ".after.")
            snapshot(s, p + ".NP", player_reg, {"nearbyActiveNPCs": "f32"})
        s.swap("UpdateTime")
        s.callm("time", "maininst", "UpdateWorld_Time", [])
        scan(s, p)
    return s


BOXES = [(1920, 175, 2116, 330), (2106, 165, 2298, 339)]


def capture(case, count, repatch):
    recorder.root = ROOT
    host = recorder.make_host() if repatch else ROOT / "host"
    seed, first, slot, source = (42, 2156, 6, SEED_42) if case.startswith("blue") else (43, 136, 3, ORIGINAL)
    world = ROOT / f"{case}.wld"
    shutil.copyfile(source, world)
    s = build(world, first, count, slot, case.endswith("approach"))
    (ROOT / f"{case}.save/Players").mkdir(parents=True, exist_ok=True)
    binary, log, ok = run_host(host, OSX, ROOT, case, s.end(), check=False)
    (ROOT / f"{case}.trace.txt").write_text(log)
    if not ok:
        raise RuntimeError(log[-6000:])
    detail = after_stage(log, first + count - 1)
    flat = {key: value["ret"] if isinstance(value, dict) and "ret" in value else value for key, value in s.decode(binary)}

    def obj(p):
        return {key: flat[f"{p}.{key}"] for key in (*NPC, "frameY", "frameCounter")} | {
            member: [flat[f"{p}.{member}{i}"] for i in range(4)] for member in ("ai", "localAI")}

    def rng(prefix):
        return [flat[f"{prefix}.rng{i}"] for i in range(56)]

    cursor = sum(sum(map(len, row["draws"].values())) for row in detail[:first-1]) % 55
    seed_cursor = cursor
    frames = []
    for i, calls in enumerate(detail[first-1:], first):
        p = f"f{i}"
        before, after = rng(p + ".before"), rng(p + ".after")
        current = cursor
        count_total, cursor = draws_between(current, before, after)
        assert count_total is not None, (i, current, calls)
        per_slot = {k: len(v) for k, v in calls["draws"].items()}
        frames.append(dict(frame=i, before=obj(p + ".S"), after=obj(p + ".N"),
                           player={f: flat[p + ".P." + f] for f in recorder.PLAYER},
                           time=flat[p + ".time"], day=flat[p + ".day"],
                           nearbyAfter=flat[p + ".NP.nearbyActiveNPCs"],
                           spawnRng=rng(p + ".spawn"), npcRng=after, npcCursor=cursor,
                           draws=per_slot, rolls=calls["rolls"], npcDraws=count_total))
    expected = 297 if seed == 42 else 74
    assert frames[0]["before"]["type"] == expected and frames[0]["before"]["active"]
    tiles = []
    for i, box in enumerate(BOXES):
        tiles.append(dict(box=box, cells=[[t["type"] if t["active"] else -1, t["slope"], t["half"],
                                           t["inActive"], t["liquidType"], t["liquid"], t["wall"]]
                                          for t in cells2(flat[f"tiles{i}"], *box).values()]))
    result = dict(case=case, seed=seed, npcSlot=slot,
                  environment={k: flat[k] for k in ("activeRangeX", "activeRangeY", "activeTime", "worldSurface",
                                                    "sWidth", "sHeight", "frameCount74", "frameCount297")},
                  initialRandom=rng(f"f{first}.before"), initialCursor=seed_cursor,
                  tiles=tiles, frames=frames)
    (ROOT / f"{case}.json").write_text(json.dumps(result, separators=(",", ":")))
    vectors = lambda v: tuple(struct.unpack("<f", struct.pack("<I", x))[0] for x in v)
    print(case, first, slot, "spawn", vectors(frames[0]["before"]["position"]), "style", frames[0]["before"]["aiStyle"])
    print("frame counts", flat["frameCount74"], flat["frameCount297"], "NPC ranges", flat["activeRangeX"], flat["activeRangeY"])
    print("state/frame values", Counter((f["after"]["ai"][0], f["after"]["frameY"]) for f in frames))
    print("target rolls", [(f["frame"], f["rolls"].get(str(slot))) for f in frames if f["rolls"].get(str(slot))][:20])
    print("final", vectors(frames[-1]["after"]["position"]), frames[-1]["after"]["active"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("case", choices=("opening","approach","blue","blue-approach"))
    parser.add_argument("--count", type=int, default=144)
    parser.add_argument("--reuse-host", action="store_true")
    args = parser.parse_args()
    capture(args.case, args.count, not args.reuse_host)
