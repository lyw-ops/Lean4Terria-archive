#!/usr/bin/env python3
"""World items in liquid, vanilla 1.4.5.8: full seed42 copy (probe/source, read-only) + private fixtures, independent
HOME (probe/home). Main.rand is seeded with 4242 (host op SEEDRAND) before the spawns. Items are created with Item.NewItem(null, x, y, w, h, type, stack, default x5): the 12-parameter
overload with every trailing parameter at its default (ownership NewItemOwnership default, no prefix), so the
spawn velocity comes from the vanilla Main.rand stream; frame 0 is the state right after NewItem. Each frame then
runs Main.SwapRandom("UpdateItems") + Main.instance.UpdateWorld_Items() (WorldItem.UpdateItem for slots 0..399)
and reads every tracked slot. No player Update and no Liquid.UpdateLiquid run, so nothing grabs the items and the
fixture liquid stays where it is written.  usage: capture_items.py [scenario ...] -> ../traces/<scenario>.json"""
import sys, os, json, struct
from projlib import *
TR = os.path.join(HERE, "..", "traces"); os.makedirs(TR, exist_ok=True)
F = [("position", "vec2"), ("velocity", "vec2"), ("width", "i32"), ("height", "i32"), ("wet", "bool"), ("wetCount", "u8"),
     ("lavaWet", "bool"), ("honeyWet", "bool"), ("shimmerWet", "bool"), ("beingGrabbed", "bool"), ("timeSinceItemSpawned", "i32"),
     ("shimmered", "bool"), ("shimmerTime", "f32")]
def bits(x): return "%08x" % struct.unpack("<I", struct.pack("<f", x))[0]
def air(x, y): return dict(x=x, y=y, type=0, active=False)
def stone(x, y): return dict(x=x, y=y, type=1, frameX=0, frameY=0)
def setliquid(s, x, y, amount, kind=0): s.b += bytes([84]) + struct.pack("<iiBB", x, y, amount, kind)
def item_reg(s, i): sf2reg(s, "Terraria.Main", "item"); regidx(s, i)
def snap(s, tag, slots):
    for i in slots:
        item_reg(s, i); s.callm2("%s.%d.active" % (tag, i), "reg", "get_active", [], ret="bool")
        item_reg(s, i); s.callm2("%s.%d.type" % (tag, i), "reg", "get_type", [], ret="i32")
        item_reg(s, i); s.callm2("%s.%d.stack" % (tag, i), "reg", "get_stack", [], ret="i32")
        for f, k in F: item_reg(s, i); regfield(s, "%s.%d.%s" % (tag, i, f), f, k)

def pool(kind=0, level_top=255, top_row=296, bottom_row=300):
    """the player-wet basin: walls x 2056/2065 rows 296..301, floor row 301, interior x 2057..2064 rows 295..300 air,
    liquid rows top_row..bottom_row (top row at level_top)"""
    tiles, liquids = [], []
    for x in range(2056, 2066):
        tiles.append(air(x, 295))
        for y in range(296, 302):
            tiles.append(stone(x, y) if x in (2056, 2065) or y == 301 else air(x, y))
    for x in range(2057, 2065):
        for y in range(top_row, bottom_row + 1):
            liquids.append((x, y, level_top if y == top_row else 255, kind))
    return tiles, liquids
def puddle(level, kind=0, x0=2050, x1=2066):
    return [air(x, 295) for x in range(x0, x1)], [(x, 295, level, kind) for x in range(x0, x1)]

def run(name, fixture, spawns, frames, doc=""):
    """spawns: [(x, y, w, h, type, stack)] in pixels, the NewItem rectangle"""
    tiles, liquids = fixture
    s = CStream(); setup_native(s, [], 2040, 296)          # the player stands well left of the fixtures and is never updated
    for t in tiles: s.tile(t)
    for x, y, a, k in liquids: setliquid(s, x, y, a, k)
    s.b += bytes([57]) + struct.pack("<i", 4242)          # SEEDRAND: Main.rand = new UnifiedRandom(4242), so NewItem's spawn velocity is reproducible
    for k, (x, y, w, h, typ, stack) in enumerate(spawns):
        s.callm2("spawn%d" % k, "static", "NewItem", [("null", None), ("i32", x), ("i32", y), ("i32", w), ("i32", h), ("i32", typ), ("i32", stack),
                 ("null", None), ("null", None), ("null", None), ("null", None), ("null", None)], ret="i32", static_type="Terraria.Item")
    slots = list(range(len(spawns)))
    snap(s, "f0", slots)
    for t in range(1, frames + 1):
        s.swap("UpdateItems"); s.callm("ui%d" % t, "maininst", "UpdateWorld_Items", [])
        snap(s, "f%d" % t, slots)
    res, _ = run_named("items_" + name, s); r = dict(res)
    idx = [r["spawn%d" % k]["ret"] for k in range(len(spawns))]
    assert idx == slots, idx
    out_frames = []
    for t in range(frames + 1):
        items = {}
        for i in slots:
            g = lambda f: r["f%d.%d.%s" % (t, i, f)]
            d = {f: (list(g(f)) if k == "vec2" else g(f)) for f, k in F}
            d.update(active=g("active")["ret"], type=g("type")["ret"], stack=g("stack")["ret"])
            d["position_bits"] = [bits(v) for v in d["position"]]; d["velocity_bits"] = [bits(v) for v in d["velocity"]]
            items[str(i)] = d
        out_frames.append(dict(t=t, items=items))
    out = dict(format="lean4terria-world-item-liquid-trace-v1", scenario=name, doc=doc, tiles=tiles, liquids=liquids,
               spawns=spawns, frames=out_frames)
    json.dump(out, open(os.path.join(TR, name + ".json"), "w"))
    return out

def show(o, every=10):
    print("==", o["scenario"], len(o["frames"]) - 1, "frames")
    prev = None
    for f in o["frames"]:
        for i, d in f["items"].items():
            key = (i, d["active"], d["wet"], d["lavaWet"], d["honeyWet"], d["wetCount"] > 0)
            if f["t"] % every == 0 or key != (prev or {}).get(i):
                print("  t%-3d #%s %s act=%d pos=%s vel=%s wet=%d wc=%d lava=%d honey=%d st=%d size=%dx%d" % (f["t"], i, d["type"], d["active"],
                      [round(v, 3) for v in d["position"]], [round(v, 3) for v in d["velocity"]], d["wet"], d["wetCount"], d["lavaWet"], d["honeyWet"], d["stack"], d["width"], d["height"]))
        prev = {i: (i, d["active"], d["wet"], d["lavaWet"], d["honeyWet"], d["wetCount"] > 0) for i, d in f["items"].items()}

PX = lambda tx: tx * 16
SC = {
 "i_water_fall": dict(fix=pool(), spawns=[(PX(2060), PX(285), 16, 16, 2, 1)], frames=150, doc="dirt dropped 11 tiles above the full water pool: entry, slowing, sinking, resting on the floor"),
 "i_water_spawn_inside": dict(fix=pool(), spawns=[(PX(2058), PX(298), 16, 16, 3, 5), (PX(2063), PX(300), 16, 16, 12, 2)],
    frames=120, doc="stone and copper ore spawned under water (one near the floor), sinking and settling"),
 "i_water_surface_pop": dict(fix=pool(level_top=60), spawns=[(PX(2060), PX(296), 16, 16, 2, 1), (PX(2062), PX(296) + 6, 16, 16, 2, 3)],
    frames=120, doc="spawned at the surface row (liquid 60): the upward spawn velocity carries them out, they fall back in"),
 "i_water_wall": dict(fix=pool(), spawns=[(PX(2057), PX(297), 16, 16, 2, 1), (PX(2064), PX(297), 16, 16, 9, 7)], frames=100,
    doc="dirt by the left wall and wood by the right wall under water: wall and floor collision while wet"),
 "i_puddle_65": dict(fix=puddle(65), spawns=[(PX(2052), PX(294), 16, 16, 2, 1), (PX(2060), PX(290), 16, 16, 2, 1)], frames=80,
    doc="items landing on the floor under a 65-level film: the 10x8 probe (bottom y+12) of a resting 16x16 world item reaches the surface (4720 + 191/16 < 4732)"),
 "i_puddle_64": dict(fix=puddle(64), spawns=[(PX(2052), PX(294), 16, 16, 2, 1), (PX(2060), PX(290), 16, 16, 2, 1)], frames=80,
    doc="same with level 64: the surface is exactly the probe bottom, not wet once resting"),
 "i_water_combine": dict(fix=pool(), spawns=[(PX(2060), PX(298), 16, 16, 2, 3), (PX(2060) + 4, PX(298) + 2, 16, 16, 2, 4), (PX(2061), PX(286), 16, 16, 2, 2)],
    frames=120, doc="three dirt stacks, two under water close together and one falling in: combining while wet"),
 "h_honey_fall": dict(fix=pool(kind=2), spawns=[(PX(2060), PX(285), 16, 16, 2, 1), (PX(2058), PX(298), 16, 16, 9, 3)], frames=200,
    doc="honey pool: dirt dropped from above, wood spawned inside; gravity 0.05, maxFall 3, moves by velocity*0.25"),
 "h_honey_surface": dict(fix=pool(kind=2, level_top=60), spawns=[(PX(2062), PX(296) + 6, 16, 16, 2, 3)], frames=150,
    doc="honey pool with the top row at 60: spawned at the surface, rises out and falls back"),
 "l_lava_burn": dict(fix=pool(kind=1), spawns=[(PX(2058), PX(286), 16, 16, 2, 1), (PX(2059), PX(286), 16, 16, 2337, 1), (PX(2060), PX(286), 16, 16, 17, 1),
                                               (PX(2061), PX(286), 16, 16, 173, 2), (PX(2062), PX(286), 16, 16, 175, 3), (PX(2063), PX(286), 16, 16, 3, 4)],
    frames=150, doc="lava pool: dirt (rare 0) and 2337 (rare -1) and stone burn on the first lavaWet frame; 17 (rare 1), obsidian 173 and hellstone bar 175 (IsLavaImmuneRegardlessOfRarity) sink"),
 "l_film_65": dict(fix=puddle(65, kind=1), spawns=[(PX(2052), PX(294), 16, 16, 2, 1), (PX(2060), PX(290), 16, 16, 175, 1)], frames=80,
    doc="lava film 65 on the floor: once the dirt rests, WetCollision reaches the surface, lavaWet stays, it burns"),
 "l_film_64": dict(fix=puddle(64, kind=1), spawns=[(PX(2052), PX(294), 16, 16, 2, 1), (PX(2060), PX(290), 16, 16, 175, 1)], frames=80,
    doc="lava film 64: LavaCollision (full hitbox) is true but WetCollision is not, so lavaWet is cleared and the dirt survives"),
 "s_shimmer_boundary": dict(fix=pool(kind=3), spawns=[(PX(2060), PX(285), 16, 16, 2, 1), (PX(2058), PX(298), 16, 16, 9, 3)], frames=200,
    doc="shimmer pool (kind 3): boundary capture only (shimmerWet constants, shimmerTime, transmutation); not replayed"),
}
if __name__ == "__main__":
    for name, sc in SC.items():
        if len(sys.argv) > 1 and name not in sys.argv[1:]: continue
        o = run(name, sc["fix"], sc["spawns"], sc["frames"], sc["doc"])
        show(o, every=20)
