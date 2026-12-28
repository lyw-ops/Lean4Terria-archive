#!/usr/bin/env python3
"""Vanilla 1.4.5.8 local-player water style, captured on the private Mono host (independent HOME work/home, private
world copy work/seed42_sws.wld, the Steam install is only read).

Every scenario:
  * clears a box with FILL (new Tile(): inactive, no liquid, no wall), writes its fixture tiles (SETTILE) and liquids,
  * sets the statics it needs (Main.bloodMoon/dayTime/remixWorld/infectedSeed, WorldGen+Skyblock.lowTiles,
    WorldGen.treeBG1..mushroomBG, Main.bgStyle/bgDelay/instantBGTransitionCounter, screenWidth/Height) and calls
    SceneMetrics.Reset() so the scan cache of the previous scenario is gone,
  * per frame: moves the local player (position = center - (10, 21)) and Main.screenPosition, then calls in
    Main.DoDraw order the vanilla Main.UpdateSceneMetrics(), Main.instance.DrawBG(null) (Main.ignoreErrors = true: the
    drawing half throws on the server build inside DrawBG's own try/catch, after the bgStyle half has run), and reads
    Main.SceneMetrics, Main.GetAreaToLight(), Main.Camera, GetPreferredBGStyleForPlayer(), Main.bgStyle/bgDelay/
    instantBGTransitionCounter, CalculateWaterStyle(false) and CalculateWaterStyle(true),
  * dumps the cleared box (DUMPTILES) so the Lean replay scans exactly the tiles vanilla saw.
usage: capture.py [group ...]   -> ../traces/<group>.json
"""
import os, sys, json, struct
from swlib import *
from scenarios import GROUPS, WORLDINFO_FIELDS, BG_FIELDS

TR = os.path.join(HERE, "..", "traces"); os.makedirs(TR, exist_ok=True)
SMT = "Terraria.SceneMetrics"
PROPS = ["HolyTileCount", "EvilTileCount", "BloodTileCount", "SnowTileCount", "JungleTileCount", "SandTileCount",
         "OceanSandTileCount", "DesertSandTileCount", "MushroomTileCount", "HoneyBlockCount", "MeteorTileCount",
         "DungeonTileCount", "ShimmerTileCount", "ActiveFountainColor"]
ZONES = ["ZoneSkyHeight", "ZoneOverworldHeight", "BelowSurface", "ZoneDirtLayerHeight", "ZoneRockLayerHeight",
         "ZoneUnderworldHeight", "ZoneCorrupt", "ZoneCrimson", "ZoneHallow", "ZoneJungle", "ZoneSnow", "ZoneDesert",
         "ZoneGlowshroom", "ZoneBeach"]
MAXX, MAXY = 4200, 1200

def f32bits(x): return struct.unpack("<I", struct.pack("<f", x))[0]

def set_tile(s, x, y, typ, fx=0, fy=0):
    s.tile(dict(x=x, y=y, type=typ, active=True, frameX=fx, frameY=fy))

def frame_ops(s, k, center, screen):
    cx, cy = center
    s.setf("player", "position", "vec2", (cx - 10.0, cy - 21.0))
    s.setf("player", "oldPosition", "vec2", (cx - 10.0, cy - 21.0))
    s.setf("Main", "screenPosition", "vec2", screen)
    scall(s, "f%d.upd" % k, "Terraria.Main", "UpdateSceneMetrics")
    s.callm2("f%d.dbg" % k, "maininst", "DrawBG", [("null", None)])
    t = "f%d." % k
    for c in ("X", "Y"): sm_reg(s); regf(s, "<TileCenter>k__BackingField"); regfield(s, t + "tc" + c, c, "i32")
    for c in ("X", "Y"): sm_reg(s); regf(s, "<Center>k__BackingField"); regfield(s, t + "c" + c, c, "f32")
    for p in PROPS: sm_reg(s); s.callm2(t + p, "reg", "get_" + p, [], ret="i32")
    for z in ZONES: sm_reg(s); regfield(s, t + z, z, "bool")
    for c in ("X", "Y", "Width", "Height"):
        scall(s, t + "areacall" + c, "Terraria.Main", "GetAreaToLight", ret="reg"); regfield(s, t + "area" + c, c, "i32")
    for g in ("ScaledPosition", "ScaledSize", "UnscaledPosition", "UnscaledSize"):
        for c in ("X", "Y"):
            sf2reg(s, "Terraria.Main", "Camera"); s.callm2(t + "cam" + g + c + "call", "reg", "get_" + g, [], ret="reg")
            regfield(s, t + g + c, c, "f32")
    scall(s, t + "newLighting", "Terraria.Lighting", "get_UsingNewLighting", ret="bool")
    scall(s, t + "pref", "Terraria.Main", "GetPreferredBGStyleForPlayer", ret="i32")
    for f in ("bgStyle", "bgDelay", "instantBGTransitionCounter"): s.getf(t + f, "Main", f, "i32")
    scall(s, t + "water", "Terraria.Main", "CalculateWaterStyle", [("bool", False)], ret="i32")
    scall(s, t + "waterIgnore", "Terraria.Main", "CalculateWaterStyle", [("bool", True)], ret="i32")

def clamp_box(b):
    x0, y0, x1, y1 = b
    return (max(0, x0), max(0, y0), min(MAXX - 1, x1), min(MAXY - 1, y1))

def scenario_ops(s, sc, world):
    box = clamp_box(sc["clear"])
    s.fill(*box)
    for t in sc["tiles"]: set_tile(s, *t)
    for (x, y, a, kind) in sc.get("liquids", []): s.b += bytes([84]) + struct.pack("<iiBB", x, y, a, kind)
    fl = sc["flags"]
    for f in ("bloodMoon", "dayTime", "remixWorld", "infectedSeed"): s.setf("Main", f, "bool", fl[f])
    sets(s, "Terraria.WorldGen+Skyblock", "lowTiles", "bool", fl["lowTiles"])
    for f in BG_FIELDS: sets(s, "Terraria.WorldGen", f, "i32", sc["backgrounds"][f])
    s.setf("Main", "screenWidth", "i32", sc["screen"][0]); s.setf("Main", "screenHeight", "i32", sc["screen"][1])
    b0 = sc["bg0"]
    s.setf("Main", "bgStyle", "i32", b0[0]); s.setf("Main", "bgDelay", "i32", b0[1]); s.setf("Main", "instantBGTransitionCounter", "i32", b0[2])
    sm_reg(s); s.callm2("reset", "reg", "Reset", [])
    for k, fr in enumerate(sc["frames"]):
        frame_ops(s, k, (fr[0], fr[1]), (fr[2], fr[3]))
    s.dump_tiles("dump", *box)

def parse(sc, r, box):
    frames = []
    for k, fr in enumerate(sc["frames"]):
        t = "f%d." % k
        o = {"tileCenter": [r[t + "tcX"], r[t + "tcY"]], "center_bits": [f32bits(r[t + "cX"]), f32bits(r[t + "cY"])]}
        for p in PROPS: o[p] = r[t + p]["ret"]
        for z in ZONES: o[z] = r[t + z]
        o["area"] = [r[t + "area" + c] for c in ("X", "Y", "Width", "Height")]
        for g in ("ScaledPosition", "ScaledSize", "UnscaledPosition", "UnscaledSize"):
            o[g + "_bits"] = [f32bits(r[t + g + c]) for c in ("X", "Y")]
        o["newLighting"] = r[t + "newLighting"]["ret"]
        o["pref"] = r[t + "pref"]["ret"]
        for f in ("bgStyle", "bgDelay", "instantBGTransitionCounter"): o[f] = r[t + f]
        o["water"] = r[t + "water"]["ret"]; o["waterIgnore"] = r[t + "waterIgnore"]["ret"]
        frames.append(o)
    raw = r["dump"]
    x0, y0, x1, y1 = box; h = y1 - y0 + 1
    cells = []
    for i in range(len(raw) // 12):
        typ, flags, slope, liq, lt, fx, fy, wall = struct.unpack_from("<HBBBBhhH", raw, 12 * i)
        assert not flags & 128, "null tile in dump"
        if flags & 1 or liq:
            cells.append([x0 + i // h, y0 + i % h, 1 if flags & 1 else 0, typ, liq, lt, fx, fy])
    return frames, cells

def worldinfo():
    s = CStream(); setup_native(s, [], world=SWORLD)
    for cls, f, k in WORLDINFO_FIELDS: s.gets(f, cls, f, k)
    s.dump_arr("treeX", "Terraria.Main", "treeX", "i32")
    r, _ = run_work("sws_worldinfo", s)
    out = {f: r[f] for _, f, _ in WORLDINFO_FIELDS}
    out["treeX"] = [v for v in r["treeX"] if not isinstance(v, tuple)]
    return out

def capture(groups):
    world = worldinfo()
    json.dump(world, open(os.path.join(TR, "worldinfo.json"), "w"), indent=1)
    print("worldinfo", world)
    for g in groups:
        scs = GROUPS[g](world)
        s = CStream(); setup_native(s, [], world=SWORLD)
        s.setf("Main", "ignoreErrors", "bool", True)
        spans = []
        for sc in scs:
            a = len(s.plan); scenario_ops(s, sc, world); spans.append((a, len(s.plan)))
        os.makedirs(os.path.join(WORKD, "sws_" + g + ".save", "Players"), exist_ok=True)
        data, log, ok = run_host(HOST, OSX, WORKD, "sws_" + g, s.end(), check=False)
        if not ok:
            raise SystemExit("host failed: %s\n%s" % (g, "\n".join(l for l in log.splitlines() if "Exception" in l or l.strip().startswith("at "))[:4000]))
        res = s.decode(data)
        outs = []
        for sc, (a, b) in zip(scs, spans):
            r = dict(res[a:b])
            frames, cells = parse(sc, r, clamp_box(sc["clear"]))
            outs.append(dict(sc, box=list(clamp_box(sc["clear"])), native=frames, cells=cells))
            print("%-28s frames %3d cells %5d water %s" % (sc["name"], len(frames), len(cells), [f["water"] for f in frames][-3:]))
        json.dump(dict(format="lean4terria-scene-water-style-trace-v1", group=g, world=world, scenarios=outs),
                  open(os.path.join(TR, g + ".json"), "w"))

if __name__ == "__main__":
    capture(sys.argv[1:] or list(GROUPS))
