#!/usr/bin/env python3
"""Vanilla Terraria 1.4.5.8: load a real .wld into the game's own assembly, spawn a real Player with
Player.Spawn, and run consecutive Player.Update ticks from there.  Also dumps the tile property tables
and the whole in-memory world (compared cell by cell with an independent decode of the file).

usage:
  world_ref.py --host <dir with Probe.app> --osx <game MacOS/osx dir> --work <scratch> --world <copy.wld>
               --tables <needed_tables.json> --out <reference.json> --tables-out <tables.json> [--summary <txt>]

The .wld is only read (pass a scratch copy); nothing is saved back.
"""
import argparse
import hashlib
import json
import os
import platform
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hostio import Stream, run_host  # noqa: E402
import wld_probe  # noqa: E402

WHO = 1
PW, PH = 20, 42
SNAP = [("player", n, k) for n, k in [
    ("position", "vec2"), ("velocity", "vec2"), ("direction", "i32"), ("jump", "i32"),
    ("releaseJump", "bool"), ("justJumped", "bool"), ("controlLeft", "bool"), ("controlRight", "bool"),
    ("controlJump", "bool"), ("maxRunSpeed", "f32"), ("runAcceleration", "f32"), ("runSlowdown", "f32"),
    ("accRunSpeed", "f32"), ("gravity", "f32"), ("maxFallSpeed", "f32"), ("gravDir", "f32"),
    ("jumpHeight", "i32"), ("jumpSpeed", "f32"), ("sliding", "bool"), ("slideDir", "i32"),
    ("rocketRelease", "bool"), ("fallStart", "i32"), ("stairFall", "bool"), ("sloping", "bool"),
    ("gfxOffY", "f32"), ("stepSpeed", "f32"), ("oldVelocity", "vec2"), ("oldPosition", "vec2"),
    ("wet", "bool"), ("lavaWet", "bool"), ("honeyWet", "bool"), ("shimmerWet", "bool"),
    ("statLife", "i32"), ("dead", "bool"), ("active", "bool")]]
WORLD_FIELDS = [("Main", n, k) for n, k in [
    ("maxTilesX", "i32"), ("maxTilesY", "i32"), ("leftWorld", "f32"), ("rightWorld", "f32"),
    ("topWorld", "f32"), ("bottomWorld", "f32"), ("worldSurface", "f64"), ("rockLayer", "f64"),
    ("spawnTileX", "i32"), ("spawnTileY", "i32"), ("dungeonX", "i32"), ("dungeonY", "i32"),
    ("netMode", "i32"), ("myPlayer", "i32"), ("dedServ", "bool"), ("gameMenu", "bool"),
    ("hardMode", "bool"), ("dayTime", "bool"), ("time", "f64")]]
EXTRA_TABLES = [("Terraria.Main", "tileFrameImportant", "bool"), ("Terraria.Main", "tileNoAttach", "bool"),
                ("Terraria.Main", "tileTable", "bool"), ("Terraria.Main", "tileCut", "bool"),
                ("Terraria.ID.TileID+Sets", "SaveSlopes", "bool"), ("Terraria.ID.TileID+Sets", "NotReallySolid", "bool"),
                ("Terraria.ID.TileID+Sets", "NonSolidSaveSlopes", "bool")]


def keys(s):
    return {"controlLeft": "L" in s, "controlRight": "R" in s, "controlJump": "J" in s}


def sequences():
    S = []

    def add(sid, desc, spec):
        S.append({"id": sid, "description": desc, "spec": spec})

    add("w01_idle", "stand at the spawn position", [("", 60)])
    add("w02_walk_right", "walk right", [("", 5), ("R", 600)])
    add("w03_walk_left", "walk left", [("", 5), ("L", 600)])
    add("w04_jump_in_place", "full jump, then a short jump", [("", 5), ("J", 20), ("", 60), ("J", 3), ("", 60)])
    add("w05_right_with_jumps", "walk right, jumping every 42 ticks", [("", 5)] + [("R", 30), ("RJ", 12)] * 15)
    add("w06_left_with_jumps", "walk left, jumping every 42 ticks", [("", 5)] + [("L", 30), ("LJ", 12)] * 15)
    add("w07_back_and_forth", "right 120, left 240, right 120", [("", 5), ("R", 120), ("L", 240), ("R", 120)])
    add("w08_short_hops_right", "two-tick hops while walking right", [("", 5)] + [("RJ", 2), ("R", 18)] * 25)
    add("w09_short_hops_left", "two-tick hops while walking left", [("", 5)] + [("LJ", 2), ("L", 18)] * 25)
    add("w10_hold_right_and_jump", "right and jump held together", [("", 5), ("RJ", 300)])
    add("w11_stop_and_go", "bursts of walking with pauses", [("", 5)] + [("R", 25), ("", 15), ("L", 10), ("", 10)] * 10)
    return S


def build_stream(world_path, tables, seqs, dump_world):
    s = Stream()
    s.info()
    s.setf("Main", "dedServ", "bool", True)
    s.new_main()
    s.callstatic("Terraria.Lang", "InitializeLegacyLocalization")
    s.callmain("Initialize")
    s.set_world(world_path)
    s.callstatic("Terraria.WorldGen", "serverLoadWorldCallBack")
    s.new_player()
    s.defsnap(WORLD_FIELDS)
    s.snap("world_after_load")
    for t in tables:
        s.dump_arr("table:%s::%s" % (t["type"], t["field"]), t["type"], t["field"], t["element"])
    if dump_world:
        s.dump_tiles("world_tiles", 0, 0, 4199, 1199)
    s.setf("Main", "netMode", "i32", 0)
    s.snap("world_before_sequences")
    s.defsnap(SNAP)
    for q in seqs:
        s.reset_flags()
        s.new_player()
        s.register(WHO)
        s.setf("player", "active", "bool", True)
        s.snap("fresh")
        s.spawn(1)
        s.snap("spawned")
        for ks, n in q["spec"]:
            for _ in range(n):
                for k, v in keys(ks).items():
                    s.setf("player", k, "bool", v)
                s.calli("Update", WHO)
                s.snap("tick")
    if dump_world:
        s.dump_tiles("world_tiles_after", 0, 0, 4199, 1199)
    return s


def compare_world(raw, wld_bytes):
    """Cell-by-cell comparison of the game's in-memory world with an independent decode of the file."""
    r = wld_probe.R(wld_bytes)
    fh = wld_probe.parse_file_header(r)
    offs = fh["section_offsets_raw"]
    r.p = offs[0]
    wh, _ = wld_probe.parse_world_header(r)
    W, H = wh["maxTilesX"], wh["maxTilesY"]
    r.p = offs[1]
    t, _ = wld_probe.parse_tiles(r, W, H, fh["frame_important"])
    imp = set(fh["frame_important"])
    n = W * H
    cnt = {k: 0 for k in ("null_cells", "active", "type", "halfBrick", "slope", "inActive", "liquid_amount",
                          "liquid_type", "wall", "frame_of_frame_important_tiles", "inactive_cell_type_not_zero")}
    examples = {}
    lt_map = {0: 1, 1: 2, 2: 3, 3: 4}

    def bad(k, i, a, b):
        cnt[k] += 1
        if len(examples.setdefault(k, [])) < 5:
            examples[k].append({"x": i // H, "y": i % H, "memory": a, "file": b})

    mv = memoryview(raw)
    for i in range(n):
        ty, fl, sl, liq, lt, fx, fy, wall = struct.unpack_from("<HBBBBhhH", mv, i * 12)
        if fl & 128:
            cnt["null_cells"] += 1
            continue
        ftype = t.type[i]
        factive = ftype != wld_probe.NO_TILE
        if bool(fl & 1) != factive:
            bad("active", i, bool(fl & 1), factive)
        if factive:
            if ty != ftype:
                bad("type", i, ty, ftype)
            if ty in imp and (fx, fy) != (t.frame_x[i], t.frame_y[i]):
                bad("frame_of_frame_important_tiles", i, [fx, fy], [t.frame_x[i], t.frame_y[i]])
        elif ty != 0:
            cnt["inactive_cell_type_not_zero"] += 1
        b = t.brick[i]
        if bool(fl & 2) != (b == 1):
            bad("halfBrick", i, bool(fl & 2), b)
        if sl != (b - 1 if b >= 2 else 0):
            bad("slope", i, sl, b)
        if bool(fl & 4) != bool(t.flags[i] & wld_probe.F_INACTIVE):
            bad("inActive", i, bool(fl & 4), bool(t.flags[i] & wld_probe.F_INACTIVE))
        if liq != t.liquid[i]:
            bad("liquid_amount", i, liq, t.liquid[i])
        if liq and lt_map.get(lt) != t.liquid_type[i]:
            bad("liquid_type", i, lt, t.liquid_type[i])
        if wall != t.wall[i]:
            bad("wall", i, wall, t.wall[i])
    return {"cells": n, "mismatch_counts": cnt, "examples": examples}, t, (W, H), wh


def main():
    ap = argparse.ArgumentParser()
    for a in ("--host", "--osx", "--work", "--world", "--tables", "--out", "--tables-out"):
        ap.add_argument(a, required=True)
    ap.add_argument("--summary")
    args = ap.parse_args()
    os.makedirs(args.work, exist_ok=True)
    world_path = os.path.abspath(args.world)
    wld_bytes = open(world_path, "rb").read()
    world_sha = hashlib.sha256(wld_bytes).hexdigest()
    tables = [dict(t) for t in json.load(open(args.tables))] + [
        {"type": a, "field": b, "element": c, "used_by": ["(extra)"]} for a, b, c in EXTRA_TABLES]
    seqs = sequences()

    s = build_stream(world_path, tables, seqs, True)
    d1, log1, _ = run_host(args.host, args.osx, args.work, "run1", s.end())
    d2, _, _ = run_host(args.host, args.osx, args.work, "run2", s.end())
    dec = s.decode(d1)
    assert hashlib.sha256(open(world_path, "rb").read()).hexdigest() == world_sha, "world file changed!"
    it = iter(dec)
    next(it)
    world_after_load = next(it)[1]
    tab_out = {}
    for t in tables:
        tag, v = next(it)
        n = v[-1][1]
        vals = v[:-1]
        key = "%s::%s" % (t["type"], t["field"])
        tab_out[key] = {"element": t["element"], "length": n, "used_by": t["used_by"],
                        ("true_indices" if t["element"] == "bool" else "values"): vals}
    raw = next(it)[1]
    world_before = next(it)[1]
    cmp1, tiles, (W, H), wh = compare_world(raw, wld_bytes)

    def feet(st):
        """file-decoded cells in the row just below the feet, for the columns the box spans"""
        x, y = st["position"]
        row = int((y + PH) // 16)
        out = []
        for cx in range(int(x // 16), int((x + PW - 0.001) // 16) + 1):
            if 0 <= cx < W and 0 <= row < H:
                i = cx * H + row
                out.append((tiles.type[i], tiles.brick[i]))
        return out

    out_seqs = []
    nticks = 0
    for q in seqs:
        fresh = next(it)[1]
        spawned = next(it)[1]
        events, prev = [], spawned
        stats = {"ticks": 0, "first_wet_tick": None, "slope_cells_under_feet": 0, "half_brick_cells_under_feet": 0,
                 "platform_cells_under_feet": 0, "ticks_with_gfxOffY_nonzero": 0, "ticks_with_sloping": 0,
                 "ticks_with_stairFall": 0, "upward_moves_without_jump": 0, "min_tile": None, "max_tile": None}
        seen = set()
        for ks, n in q["spec"]:
            for _ in range(n):
                a = next(it)[1]
                events.append({"keys": ks, "after": a})
                stats["ticks"] += 1
                if (a["wet"] or a["lavaWet"] or a["honeyWet"] or a["shimmerWet"]) and stats["first_wet_tick"] is None:
                    stats["first_wet_tick"] = stats["ticks"]
                for cx_t in feet(a):
                    pass
                x, y = a["position"]
                row = int((y + PH) // 16)
                for cx in range(int(x // 16), int((x + PW - 0.001) // 16) + 1):
                    i = cx * H + row
                    if (cx, row) in seen:
                        continue
                    seen.add((cx, row))
                    if tiles.type[i] != wld_probe.NO_TILE:
                        if tiles.brick[i] >= 2:
                            stats["slope_cells_under_feet"] += 1
                        elif tiles.brick[i] == 1:
                            stats["half_brick_cells_under_feet"] += 1
                        if tiles.type[i] == 19:
                            stats["platform_cells_under_feet"] += 1
                if a["gfxOffY"] != 0:
                    stats["ticks_with_gfxOffY_nonzero"] += 1
                if a["sloping"]:
                    stats["ticks_with_sloping"] += 1
                if a["stairFall"]:
                    stats["ticks_with_stairFall"] += 1
                if a["position"][1] < prev["position"][1] and prev["jump"] == 0 and a["jump"] == 0 and prev["velocity"][1] >= 0:
                    stats["upward_moves_without_jump"] += 1
                tx, ty = int(x // 16), int(y // 16)
                stats["min_tile"] = [min(tx, stats["min_tile"][0]), min(ty, stats["min_tile"][1])] if stats["min_tile"] else [tx, ty]
                stats["max_tile"] = [max(tx, stats["max_tile"][0]), max(ty, stats["max_tile"][1])] if stats["max_tile"] else [tx, ty]
                prev = a
                nticks += 1
        out_seqs.append({"id": q["id"], "description": q["description"],
                         "keys_per_tick_runs": [[k, n] for k, n in q["spec"]],
                         "fresh_player_before_spawn": fresh, "spawned_state": spawned,
                         "path_stats": stats, "events": events})
    raw_after = next(it)[1]
    assert next(it, None) is None
    changed = sum(1 for i in range(0, len(raw), 12) if raw[i:i + 12] != raw_after[i:i + 12])

    macos = os.path.join(os.path.abspath(args.host), "Probe.app", "Contents", "MacOS", "Probe.bin.osx")
    res = os.path.join(os.path.abspath(args.host), "Probe.app", "Contents", "Resources")
    sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
    tables_doc = {"source": "read from the running game after Main.Initialize() and the world load (executed, not derived)",
                  "assembly_sha256": sha(os.path.join(res, "TerrariaServer.exe")), "tables": tab_out}
    with open(args.tables_out, "w") as f:
        json.dump(tables_doc, f, indent=1)
    sp = out_seqs[0]["spawned_state"]
    doc = {
        "reference_format": 4,
        "evidence": "executed: the real world file loaded by the game's own WorldFile.LoadWorld, Player.Spawn and Player.Update of TerrariaServer.exe 1.4.5.8, in-process on the game's bundled Mono",
        "architecture": {"host_machine": platform.machine(), "host_system": platform.platform(),
                         "runtime": "the game's own Mono launcher (universal binary) run natively; no translation layer",
                         "runtime_binary_sha256": sha(macos)},
        "game": {"assembly_sha256": sha(os.path.join(res, "TerrariaServer.exe")), "assembly_version": "1.4.5.8"},
        "world_file": {"path_used": world_path, "sha256": world_sha, "size": len(wld_bytes),
                       "note": "a scratch copy; still byte-identical after both runs"},
        "initialization": {
            "process": ["Program.SavePath = <scratch dir>", "Main.dedServ = true", "Main.instance = new Main()",
                        "Lang.InitializeLegacyLocalization()", "Main.Initialize()",
                        "Main.ActiveWorldFileData = WorldFile.GetAllMetadata(<copy.wld>, false)",
                        "WorldGen.serverLoadWorldCallBack()   (WorldFile.LoadWorld(), SetOngoingToTemps, Hooks.WorldLoaded - the real server's load routine)",
                        "tables and the whole Main.tile dumped; then Main.netMode = 0",
                        "NOT done: Main.Update / world ticking (liquids, grass, time do not advance), networking, saving"],
            "per_sequence": ["player = new Player(); Main.player[%d] = player; player.whoAmI = %d; player.active = true" % (WHO, WHO),
                             "player.Spawn(PlayerSpawnContext.SpawningIntoWorld)",
                             "then per tick: controlLeft/controlRight/controlJump assigned, player.Update(%d)" % WHO],
            "update_branch": "NON-LOCAL: Main.myPlayer == 0 and the player is index %d, so Update keeps the control fields it is given "
                             "and skips local-only code (input polling, fall damage, camera). The local branch cannot run in the server assembly." % WHO,
        },
        "world_fields_after_load": world_after_load,
        "world_fields_before_sequences": world_before,
        "spawn": {"Main.spawnTile": [world_after_load["Main.spawnTileX"], world_after_load["Main.spawnTileY"]],
                  "player_position_after_Spawn": sp["position"], "position_bits": sp["position_bits"],
                  "velocity_after_Spawn": sp["velocity"], "fallStart_after_Spawn": sp["fallStart"],
                  "direction_after_Spawn": sp["direction"],
                  "relation": "position == (spawnTileX*16 + 8 - width/2, spawnTileY*16 - height) = (%g, %g)" % (
                      world_after_load["Main.spawnTileX"] * 16 + 8 - PW / 2, world_after_load["Main.spawnTileY"] * 16 - PH)},
        "self_checks": {
            "two_runs_byte_identical": d1 == d2,
            "memory_world_vs_independent_file_decode": cmp1,
            "world_cells_changed_by_spawn_and_all_sequences": changed,
            "spawn_identical_for_every_sequence": all(q["spawned_state"] == sp for q in out_seqs),
        },
        "conventions": {"events": "one Update per event; `keys` are the keys held that tick (L, R, J); `after` is the snapshot after the tick",
                        "floats": "`*_bits` are raw IEEE-754 single patterns",
                        "path_stats": "computed by this script from the file decode along the recorded path, not by the game"},
        "snapshot_fields": [n + ":" + k for _, n, k in SNAP],
        "tables_file": os.path.basename(args.tables_out),
        "sequence_count": len(out_seqs), "tick_count": nticks,
        "sequences": out_seqs,
    }
    with open(args.out, "w") as f:
        json.dump(doc, f, indent=1)
    if args.summary:
        with open(args.summary, "w") as f:
            f.write("# sequence | tick | keys | position bits | velocity bits | direction jump releaseJump | wet gfxOffY stepSpeed sloping stairFall\n")
            for q in out_seqs:
                for i, ev in enumerate(q["events"]):
                    a = ev["after"]
                    f.write("%s | %d | %s | %s %s | %s %s | %d %d %d | %d %s %s %d %d\n" % (
                        q["id"], i + 1, ev["keys"] or "-", *a["position_bits"], *a["velocity_bits"], a["direction"], a["jump"],
                        a["releaseJump"], a["wet"], a["gfxOffY_bits"], a["stepSpeed_bits"], a["sloping"], a["stairFall"]))
    print("world", {k: v for k, v in world_after_load.items()})
    print("spawn", doc["spawn"])
    print("tables", {k.split("::")[-1]: (len(v.get("true_indices", v.get("values"))), v["length"]) for k, v in tab_out.items()})
    print("checks", json.dumps({k: v for k, v in doc["self_checks"].items()})[:1800])
    for q in out_seqs:
        print("%-26s %s" % (q["id"], q["path_stats"]))
    if log1.strip():
        print("host output:", log1.strip()[:1500])


if __name__ == "__main__":
    main()
