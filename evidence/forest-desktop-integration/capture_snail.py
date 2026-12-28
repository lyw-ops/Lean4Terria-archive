#!/usr/bin/env python3
"""Capture the naturally generated seed-42 snail in its original slot."""
import json
from pathlib import Path
import shutil
import struct
import sys

sys.dont_write_bytecode = True
root = Path(__file__).resolve().parent
sys.path.insert(0, str(root / "desktop-load"))
from capture_opening import CStream, GUC0, LOAD_SEED, OSX, RESOURCES, WHO, bstr, client_init, npc_reg, player_reg, run_host, sets, snapshot
from plrlib import HOST

fields = dict(active="bool", friendly="bool", type="i32", aiStyle="i32", target="i32", life="i32", lifeMax="i32",
              width="i32", height="i32", position="vec2", velocity="vec2", oldPosition="vec2", oldVelocity="vec2",
              spriteDirection="i32", direction="i32", directionY="i32", wet="bool", noGravity="bool",
              noTileCollide="bool", collideX="bool", collideY="bool", scale="f32", timeLeft="i32", npcSlots="f32",
              catchableNPCTempImmunityCounter="i32", gfxOffY="f32", stepSpeed="f32", frameCounter="f64", rotation="f32")


def capture(frames):
    from capture_opening import regf, regidx, regval

    scratch = root / "snail-native"
    scratch.mkdir(exist_ok=True)
    world = scratch / "snail.wld"
    shutil.copyfile(root / "desktop-load/seed42-small-copy.wld", world)
    stream = CStream()
    stream.info()
    stream.setf("Main", "dedServ", "bool", True)
    stream.new_main()
    stream.callstatic("Terraria.Lang", "InitializeLegacyLocalization")
    stream.callmain("Initialize")
    sets(stream, "Terraria.Liquid", "cycles", "i32", 7)
    sets(stream, "Terraria.Liquid", "curMaxLiquid", "i32", 25000)
    stream.seed(LOAD_SEED)
    stream.set_world(str(world))
    stream.callstatic("Terraria.WorldGen", "serverLoadWorldCallBack")
    stream.setf("Main", "netMode", "i32", 0)
    client_init(stream)
    stream.new_player()
    stream.register(WHO)
    stream.setf("player", "active", "bool", True)
    stream.spawn(1)
    stream.setf("Main", "myPlayer", "i32", WHO)
    player_reg(stream)
    stream.callm2("scene", "reg", "UpdateSceneMetrics", [])
    player_reg(stream)
    stream.callm2("biomes", "reg", "UpdateBiomes", [])

    def actor(prefix):
        def register(s):
            npc_reg(s, 4)
        snapshot(stream, prefix, register, fields)
        npc_reg(stream, 4)
        regf(stream, "frame")
        regf(stream, "Y")
        regval(stream, f"{prefix}.frameY", "i32")
        for field in ("ai", "localAI"):
            for i in range(4):
                npc_reg(stream, 4)
                regf(stream, field)
                regidx(stream, i)
                regval(stream, f"{prefix}.{field}{i}", "f32")

    start = 3828
    for t in range(1, frames + 1):
        stream.callstatic("Terraria.NPC", "UpdateProtectedSpawnSlots")
        stream.b += bytes([84]) + bstr("Terraria.Main, TerrariaServer") + bstr("_gameUpdateCount") + struct.pack("<I", GUC0+t)
        stream.swap("UpdatePlayers")
        stream.calli("Update", WHO)
        stream.swap("SpawnNPCs")
        stream.callm("spawn", "maininst", "UpdateWorld_SpawnNPCs", [])
        if start <= t:
            actor(f"t{t}.spawn")
        stream.setf("player", "immune", "bool", True)
        stream.setf("player", "immuneTime", "i32", 60)
        stream.swap("UpdateNPCs")
        stream.callm("npcs", "maininst", "UpdateWorld_NPCs", [])
        if start <= t:
            actor(f"t{t}.after")
        stream.swap("UpdateTime")
        stream.callm("time", "maininst", "UpdateWorld_Time", [])
        player_reg(stream)
        stream.callm2("scene", "reg", "UpdateSceneMetrics", [])

    (scratch / "snail.save/Players").mkdir(parents=True, exist_ok=True)
    data, log, ok = run_host(HOST, OSX, scratch, "snail", stream.end(), check=False)
    (scratch / "native.log").write_text(log)
    if not ok:
        raise RuntimeError(log[-6000:])
    rows = {}
    for key, contents in stream.decode(data):
        if not key.startswith("t") or "." not in key:
            continue
        tick, stage, field = key.split(".")
        rows.setdefault(int(tick[1:]), {}).setdefault(stage, {})[field] = contents
    assert rows[3832]["spawn"]["type"] == 359
    assert rows[3832]["spawn"]["active"]
    (scratch / "snail.json").write_text(json.dumps(rows, separators=(",", ":")))
    for t in (3832, 3833, frames):
        print(t, rows[t]["spawn"], rows[t]["after"])


if __name__ == "__main__":
    capture(int(sys.argv[1]))
