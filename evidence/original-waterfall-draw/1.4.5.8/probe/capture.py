#!/usr/bin/env python3
"""Vanilla WaterfallManager captures (TerrariaServer 1.4.5.8, private Mono host, independent HOME, private seed42 copy).

Each scene: fixture on the sky of seed42 (cleared box) -> new WaterfallManager -> optional frame counters / maxWaterfallCount ->
FindWaterfalls(forced) [optionally several unforced calls] -> source list -> CPU TileBatch + tagged textures + synthetic light
-> Main.liquidAlpha -> WaterfallManager.Draw() -> read back everything.

Two host runs per scene (deterministic): pass A reads the TileBatch / light-list counts, pass B reads every element up to them.
Output ../traces/<scene>.json: inputs (tiles of the whole region the manager can touch, globals, light map, tile rule tables)
and outputs (sources, stopAtStep after Draw, batches in creation order with their sprites, pass textures, per-frame lights,
ambient fields).  The frame-counter clock is a separate scene kind ("clock").
usage: capture.py [scene ...]"""
import sys, os, json, struct
from wflib import *
from scenes import SCENES

def light_fn(seed):
    """synthetic light: multiples of 1/8 so that v * 255 is exact in float32 and in double"""
    def f(x, y):
        return (((x * 3 + y + seed) % 9) / 8.0, ((x + y * 5 + seed) % 7) / 8.0, ((x * 7 + y * 2 + seed) % 5) / 4.0)
    return f

def scan_region(sc):
    q = sc.get("quality", 1.0)
    dist = int(struct.unpack("<f", struct.pack("<f", 75.0 * struct.unpack("<f", struct.pack("<f", q))[0]))[0]) + 25
    sx, sy, sw, sh = sc["camera"]
    x0 = int(sx / 16.0 - 1.0) - dist; x1 = int((sx + sw) / 16.0) + 2 + dist
    y0 = int(sy / 16.0 - 1.0) - dist; y1 = int((sy + sh) / 16.0) + 2 + 20
    m = dist + 3
    return max(0, x0 - m), max(0, y0 - m), x1 + m, y1 + m

def base_stream(sc):
    s = CStream(); setup_native(s, [], 2040, 296)
    X0, Y0 = sc["origin"]
    tiles, walls, liquids = build_wf(s, X0, Y0, sc["rows"], sc.get("liq"), sc.get("walls"))
    for (x, y, k) in sc.get("extra_liquid", []):
        s.b += bytes([84]) + struct.pack("<iiBB", x, y, k[0], k[1])
    if "worldSurface" in sc: s.setf("Main", "worldSurface", "f64", sc["worldSurface"])
    sx, sy, sw, sh = sc["camera"]
    camera(s, sx, sy, sw, sh, sc.get("quality", 1.0))
    for f, k, v in sc.get("globals", []):
        if k == "i32": s.setf("Main", f, "i32", v)
        elif k == "bool": s.setf("Main", f, "bool", v)
        elif k == "u8": s.setf("Main", f, "u8", v)
    new_manager(s)
    if "maxWaterfallCount" in sc: unstash(s, SL_WM); regsetf(s, "maxWaterfallCount", "i32", sc["maxWaterfallCount"])
    if "findCount" in sc: unstash(s, SL_WM); regsetf(s, "findWaterfallCount", "i32", sc["findCount"])
    return s

def globals_read(s):
    for f, k in (("worldSurface", "f64"), ("maxTilesX", "i32"), ("maxTilesY", "i32"), ("DiscoR", "i32"), ("DiscoG", "i32"),
                 ("DiscoB", "i32"), ("netMode", "i32"), ("gamePaused", "bool"), ("screenWidth", "i32"), ("screenHeight", "i32"),
                 ("gfxQuality", "f32")):
        s.getf("g." + f, "Main", f, k)
    s.getf("g.screenPosition", "Main", "screenPosition", "vec2")
    s.getf("g.mouseTextColor", "Main", "mouseTextColor", "u8")

AMB = ("ambientWaterfallX", "ambientWaterfallY", "ambientWaterfallStrength", "ambientLavafallX", "ambientLavafallY", "ambientLavafallStrength")

def scene_stream(sc, counts=None):
    s = base_stream(sc)
    globals_read(s)
    X0, Y0 = sc["origin"]; W, H = len(sc["rows"][0]), len(sc["rows"])
    rx0, ry0, rx1, ry1 = scan_region(sc)
    s.dump_tiles("tiles", rx0, ry0, rx1, ry1)
    for i in range(sc.get("unforced", 0)):
        find(s, False)
        unstash(s, SL_WM); rfield(s, "pre%d.findWaterfallCount" % i, "findWaterfallCount", "i32")
        unstash(s, SL_WM); rfield(s, "pre%d.currentMax" % i, "currentMax", "i32")
    find(s, sc.get("forced", True))
    nsrc = counts["src"] if counts else 0
    read_sources(s, "src", nsrc)
    if sc.get("frames"): set_frames(s, sc["frames"])
    install_tilebatch(s); install_textures(s)
    lx0, ly0, lw, lh = X0 - 6, Y0 - 6, W + 12, H + 12
    install_light(s, lx0, ly0, lw, lh, light_fn(sc.get("lightSeed", 0)))
    newreg(s, "System.Collections.Generic.List`1[[Terraria.Graphics.Light.LightingEngine+PerFrameLight%s]], mscorlib" % TS); stash(s, SL_TMP)
    unstash(s, SL_LE); regsetslot(s, "_perFrameLights", SL_TMP)
    alphas = sc.get("liquidAlpha", [1.0] + [0.0] * 14)
    set_liquid_alpha(s, alphas)
    calls = sc.get("draws", 1)
    for _ in range(calls):
        unstash(s, SL_WM); callreg(s, "draw", "Draw", [])
    read_sources(s, "after", nsrc)
    for f in ("currentMax", "qualityMax", "waterfallDist"):
        unstash(s, SL_WM); rfield(s, "after.%s" % f, f, "i32")
    for f in AMB: s.getf("amb." + f, "Main", f, "f32")
    if counts:
        read_tilebatch(s, "tb", counts["queued"], counts["batches"], counts["slices"])
        read_pass_texture_widths(s, "tb", counts["textures"])
        for i in range(counts["lights"]):
            unstash(s, SL_LE); regf2(s, "_perFrameLights"); regf2(s, "_items"); arridx(s, i); stash(s, SL_TMP)
            unstash(s, SL_TMP); regf2(s, "Position"); rfield(s, "L%d.x" % i, "X", "i32")
            unstash(s, SL_TMP); regf2(s, "Position"); rfield(s, "L%d.y" % i, "Y", "i32")
            for c in "XYZ":
                unstash(s, SL_TMP); regf2(s, "Color"); rfield(s, "L%d.%s" % (i, c), c, "f32")
    else:
        read_tilebatch(s, "tb", 0, 0, 0)
        unstash(s, SL_LE); regf2(s, "_perFrameLights"); rfield(s, "lights", "_size", "i32")
    s.dump_arr("rules.tileSolid", "Terraria.Main", "tileSolid", "bool")
    s.dump_arr("rules.tileSolidTop", "Terraria.Main", "tileSolidTop", "bool")
    s.dump_arr("rules.Platforms", "Terraria.ID.TileID+Sets", "Platforms", "bool")
    s.dump_arr("rules.BWDBS", "Terraria.ID.TileID+Sets", "BlocksWaterDrawingBehindSelf", "bool")
    return s

def bits(x): return "%08x" % struct.unpack("<I", struct.pack("<f", x))[0]

def run_scene(name, sc):
    s = scene_stream(sc)
    res, _ = run_named("wf_" + name + "_a", s); r = dict(res)
    counts = dict(src=r["src.currentMax"], queued=r["tb._queuedSpriteCount"], batches=r["tb._batchCount"],
                  slices=r["tb._batchDataCount"], textures=r["tb._passTextureCount"], lights=r["lights"])
    s = scene_stream(sc, counts)
    res, _ = run_named("wf_" + name, s); r = dict(res)
    rx0, ry0, rx1, ry1 = scan_region(sc)
    raw = r["tiles"]; cells = []
    hgt = ry1 - ry0 + 1
    for k in range(len(raw) // 12):
        t, fl, sl, lq, lt, fx, fy, wall = struct.unpack_from("<HBBBBhhH", raw, k * 12)
        x, y = rx0 + k // hgt, ry0 + k % hgt
        if fl & 128: continue
        if (fl & 1) or lq or lt or wall:
            cells.append([x, y, t, fl & 7, sl, lq, lt, wall])
    srcs = [dict(x=r["src.w%d.x" % i], y=r["src.w%d.y" % i], type=r["src.w%d.type" % i]) for i in range(counts["src"])]
    after = [r["after.w%d.stopAtStep" % i] for i in range(counts["src"])]
    batches = []
    for b in range(counts["batches"]):
        bb = {f: r["tb.b%d.%s" % (b, f)] for f in ("LayerStack", "Texture", "Head", "Tail", "Length", "NextSprite")}
        # walk the slices: lengths 2, 2, 4, 8, ... (LayerBatch.CurrentSliceIsFull), linked by DataSlice.Next
        idx, left, sl, sprites = [], bb["Length"], bb["Head"], []
        while left > 0:
            st, ln = r["tb.d%d.Start" % sl], r["tb.d%d.Length" % sl]
            take = min(ln, left); idx += list(range(st, st + take)); left -= take; sl = r["tb.d%d.Next" % sl]
        for i in idx:
            sp = {"%s%s" % (a, c): bits(r["tb.s%d.%s%s" % (i, a, c)]) for a, c in SD_FIELDS}
            for c in ("TopLeftColor", "TopRightColor", "BottomLeftColor", "BottomRightColor"):
                sp[c] = "%08x" % r["tb.s%d.%s" % (i, c)]
            sp["Rotation"] = bits(r["tb.s%d.Rotation" % i]); sp["Effects"] = r["tb.s%d.Effects" % i]
            sprites.append(sp)
        bb["texture"] = r["tb.pt%d" % bb["Texture"]] - 1000
        bb["sprites"] = sprites
        batches.append(bb)
    lights = [dict(x=r["L%d.x" % i], y=r["L%d.y" % i], r=bits(r["L%d.X" % i]), g=bits(r["L%d.Y" % i]), b=bits(r["L%d.Z" % i]))
              for i in range(counts["lights"])]
    X0, Y0 = sc["origin"]; W, H = len(sc["rows"][0]), len(sc["rows"])
    lx0, ly0, lw, lh = X0 - 6, Y0 - 6, W + 12, H + 12
    lf = light_fn(sc.get("lightSeed", 0))
    light = [[x, y] + [min(255, int(v * 255.0)) for v in lf(x, y)] for x in range(lx0, lx0 + lw) for y in range(ly0, ly0 + lh)]
    rules = {k[6:]: [i for i in r[k] if not isinstance(i, tuple)] for k in r if k.startswith("rules.")}   # decoder: true indices + ("len", n)
    g = {k[2:]: r[k] for k in r if k.startswith("g.")}
    out = dict(format="lean4terria-waterfall-trace-v1", scene=name, doc=sc.get("doc", ""), spec={k: v for k, v in sc.items() if k != "doc"},
               globals=g, region=[rx0, ry0, rx1, ry1], cells=cells, lightArea=[lx0, ly0, lw, lh], light=light, rules=rules,
               counts=counts, sources=srcs, waterfallDist=r["after.waterfallDist"], qualityMax=r["after.qualityMax"],
               pre=[(r["pre%d.findWaterfallCount" % i], r["pre%d.currentMax" % i]) for i in range(sc.get("unforced", 0))],
               stopAfter=after, batches=batches, lights=lights,
               ambient={f: bits(r["amb." + f]) for f in AMB},
               queued=counts["queued"], layered=r["tb._layeredSortingEnabled"])
    json.dump(out, open(os.path.join(TRACES, name + ".json"), "w"))
    print("== %-18s sources %2d batches %2d sprites %4d lights %3d" % (name, len(srcs), len(batches), sum(len(b["sprites"]) for b in batches), len(lights)))
    return out

def run_clock(name, sc):
    """frame clock: UpdateFrame() n times from a given start state, all twelve counters after every call"""
    s = CStream(); setup_native(s, [], 2040, 296); new_manager(s)
    if sc.get("frames"): set_frames(s, sc["frames"])
    for k in range(sc["n"]):
        unstash(s, SL_WM); callreg(s, "uf", "UpdateFrame", [])
        frames(s, "k%d" % k)
    res, _ = run_named("wf_" + name, s); r = dict(res)
    seq = [[r["k%d.%s" % (k, f)] for f in FRAME_FIELDS] for k in range(sc["n"])]
    json.dump(dict(format="lean4terria-waterfall-clock-v1", scene=name, start=sc.get("frames", {}), fields=FRAME_FIELDS, frames=seq),
              open(os.path.join(TRACES, name + ".json"), "w"))
    print("== %-18s %d frames" % (name, len(seq)))

if __name__ == "__main__":
    names = sys.argv[1:] or list(SCENES)
    for n in names:
        sc = SCENES[n]
        (run_clock if sc.get("kind") == "clock" else run_scene)(n, sc)
