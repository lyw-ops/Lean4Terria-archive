"""WaterfallManager probe library (vanilla 1.4.5.8, private Mono host; independent HOME probe/home; private seed42 copy
work/seed42_tree.wld, sha256 910d73d8...d75652).

A scene clears a box in the sky above seed42 (no world tiles there), writes tiles / walls / liquids from character grids,
sets the camera globals, then
  1. creates a fresh `new WaterfallManager()` (op 92) and calls FindWaterfalls(true) on it; the source list
     (`currentMax`, `waterfalls[i].{x,y,type}`) is read back;
  2. (draw scenes) installs a CPU-only TileBatch as Main.tileBatch: an uninitialized TileBatch (op 91) whose queue arrays and
     dictionaries are the ones its constructor allocates (no GraphicsDevice, no SpriteBatch, no vertex buffers: only End/Flush
     touch the GPU and they are never called); the 28 waterfall textures are uninitialized Asset<Texture2D> whose Value is an
     uninitialized Texture2D with Width = 1000 + index (the waterfall Draw overload never reads the size; the width is only a
     tag to identify the texture of each batch);
     the active LightingEngine gets a synthetic light map (op 92 LightMap, SetSize, set_Item) over the box;
     then WaterfallManager.Draw() runs unchanged (it calls DrawWaterfall(style, alpha) per visible water style), and the
     TileBatch queue is read back: _batches (LayerStack, Texture, Head, Length), _batchData slices and every SpriteData.
"""
import os, sys, json, struct
from projlib import *                      # CStream, setup_native, regfield, sf2reg, regsetf (LiquidRenderer probe lineage)

TRACES = os.path.join(HERE, "..", "traces"); os.makedirs(TRACES, exist_ok=True)
TS = ", TerrariaServer"
FNA = ", FNA"
TB = "Terraria.Graphics.TileBatch"

# ---- ops 89-97 -------------------------------------------------------------------------------------------------------
def stash(s, k): s.b += bytes([89]) + struct.pack("<i", k)
def unstash(s, k): s.b += bytes([90]) + struct.pack("<i", k)
def uninit(s, aq): s.b += bytes([91]) + bstr(aq)
def newreg(s, aq): s.b += bytes([92]) + bstr(aq)
def newarr(s, aq, n): s.b += bytes([93]) + bstr(aq) + struct.pack("<i", n)
def regsetslot(s, field, k): s.b += bytes([94]) + bstr(field) + struct.pack("<i", k)
def staticsetslot(s, aq, field, k): s.b += bytes([95]) + bstr(aq) + bstr(field) + struct.pack("<i", k)
def arrsetslot(s, k, idx): s.b += bytes([96]) + struct.pack("<ii", k, idx)
def box_i32(s, v): s.b += bytes([97, 1]) + struct.pack("<i", v)
def box_f32(s, v): s.b += bytes([97, 2]) + struct.pack("<f", v)
def box_bool(s, v): s.b += bytes([97, 0]) + struct.pack("<?", v)
def box_vec2(s, x, y): s.b += bytes([97, 3]) + struct.pack("<ff", x, y)
def box_rect(s, x, y, w, h): s.b += bytes([97, 5]) + struct.pack("<iiii", x, y, w, h)
def box_vec3(s, x, y, z): s.b += bytes([97, 6]) + struct.pack("<fff", x, y, z)
def regf2(s, field): s.b += bytes([69]) + bstr(field)
def arridx(s, i): s.b += bytes([88]) + struct.pack("<i", i)
def rfield(s, tag, field, kind):
    """op 81 with kinds bool/i32/f32/vec2/u8 and 'u32' (WriteVal kind 8, read as a signed int)"""
    if kind == "u32":
        s.b += bytes([81]) + bstr(field) + bytes([8]); s.plan.append((tag, "<I"))
    elif kind == "u16":
        s.b += bytes([81]) + bstr(field) + bytes([9]); s.plan.append((tag, "<i"))
    else:
        regfield(s, tag, field, kind)
def callreg(s, tag, name, args, ret=None):
    """CALLM on L_REG; args (kind, value) with kinds bool/i32/f32/str and ('slot', k) -> object in slot k"""
    b = bytes([52, 10]) + bstr(name) + bytes([len(args)])
    for k, v in args:
        if k == "slot": b += bytes([14]) + struct.pack("<i", v)
        else:
            b += bytes([AK[k]])
            b += struct.pack({"bool": "<?", "i32": "<i", "f32": "<f"}[k], v) if k != "str" else bstr(v)
    b += bytes([RK[ret]])
    s.b += b
    s.plan.append((tag, ("callm2", ret, sum(1 for k, _ in args if k == "i32"))))
def static_set(s, aq, field, slot, boxer, *vals):
    boxer(s, *vals); stash(s, slot); staticsetslot(s, aq, field, slot)

# slots: 0 manager, 1 tilebatch, 2 scratch, 3 lighting engine, 4 light map, 5.. textures/assets scratch
SL_WM, SL_TB, SL_TMP, SL_LE, SL_LM, SL_TEX, SL_ASSET, SL_ARR = 0, 1, 2, 3, 4, 5, 6, 7

# ---- scene construction -------------------------------------------------------------------------------------------------
# tiles: '.' air, '#' stone(1), 'h' stone half brick, '1'..'4' stone slopes, 'p' wood platform (19), 'c' cloud (189),
# 'r' rain cloud (196), 's' snow cloud (460), 'z' tile 717, 'f' tile 546, 'a' actuated (inactive) stone, 'g' glass? no:
# 'k' tile 54 (glass, BlocksWaterDrawingBehindSelf), 'm' tile 160 (rainbow brick), 'n' tile 262 (amethyst gemspark? 262..268)
TILE_WF = {".": None, "#": dict(type=1), "h": dict(type=1, halfBrick=True), "1": dict(type=1, slope=1), "2": dict(type=1, slope=2),
           "3": dict(type=1, slope=3), "4": dict(type=1, slope=4), "p": dict(type=19), "c": dict(type=189), "r": dict(type=196),
           "s": dict(type=460), "z": dict(type=717), "f": dict(type=546), "a": dict(type=1, inActive=True), "k": dict(type=54),
           "m": dict(type=160), "n": dict(type=262), "o": dict(type=265), "q": dict(type=268), "H": dict(type=19, halfBrick=True),
           "P": dict(type=19, slope=1), "w": dict(type=30), "W": dict(type=30, halfBrick=True),
           "M": dict(type=160, slope=1), "N": dict(type=160, slope=2), "A": dict(type=160, inActive=True),
           "G": dict(type=262, inActive=True), "E": dict(type=266, inActive=True)}
# liquids: char -> (amount, liquidType); '0'-suffixed kinds keep a stale liquidType with zero amount
LIQ_WF = {"W": (255, 0), "x": (200, 0), "w": (128, 0), "v": (60, 0), "t": (10, 0), "q": (16, 0), "e": (15, 0), "u": (161, 0),
          "y": (160, 0), "L": (255, 1), "l": (128, 1), "H": (255, 2), "n": (100, 2), "S": (255, 3), "s": (60, 3),
          "0": (0, 1), "8": (0, 2), "9": (0, 3), "k": (1, 0)}

def build_wf(s, x0, y0, rows, liq=None, walls=None, clear=2):
    """clears [x0-clear, x0+w+clear) x [y0-clear, y0+h+clear) to air (no wall, no liquid, liquidType 0), then writes the grids"""
    w, h = len(rows[0]), len(rows)
    for x in range(x0 - clear, x0 + w + clear):
        for y in range(y0 - clear, y0 + h + clear):
            s.tile(dict(x=x, y=y, type=0, active=False))
    tiles = []
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            t = TILE_WF[ch]
            if t is None: continue
            d = dict(x=x0 + i, y=y0 + j, frameX=0, frameY=0, **t); s.tile(d); tiles.append(d)
    wl = []
    if walls:
        for j, row in enumerate(walls):
            for i, ch in enumerate(row):
                if ch != ".":
                    wall = {"w": 1, "i": 318, "j": 4}[ch]
                    s.b += bytes([63]) + struct.pack("<iiH", x0 + i, y0 + j, wall); wl.append((x0 + i, y0 + j, wall))
    liquids = []
    if liq:
        for j, row in enumerate(liq):
            for i, ch in enumerate(row):
                if ch in LIQ_WF:
                    a, k = LIQ_WF[ch]
                    s.b += bytes([84]) + struct.pack("<iiBB", x0 + i, y0 + j, a, k); liquids.append((x0 + i, y0 + j, a, k))
    return tiles, wl, liquids

def camera(s, sx, sy, sw, sh, quality):
    s.setf("Main", "screenPosition", "vec2", (sx, sy))
    s.setf("Main", "screenWidth", "i32", sw); s.setf("Main", "screenHeight", "i32", sh)
    s.setf("Main", "gfxQuality", "f32", quality)

def new_manager(s):
    newreg(s, "Terraria.WaterfallManager" + TS); stash(s, SL_WM)

def find(s, forced=True):
    unstash(s, SL_WM); callreg(s, "find", "FindWaterfalls", [("bool", forced)])

def read_sources(s, tag, n_max):
    """currentMax, qualityMax, waterfallDist, then waterfalls[0..n_max) x/y/type/stopAtStep"""
    for f in ("currentMax", "qualityMax", "waterfallDist", "findWaterfallCount"):
        unstash(s, SL_WM); rfield(s, "%s.%s" % (tag, f), f, "i32")
    for i in range(n_max):
        for f in ("x", "y", "type", "stopAtStep"):
            unstash(s, SL_WM); regf2(s, "waterfalls"); arridx(s, i); rfield(s, "%s.w%d.%s" % (tag, i, f), f, "i32")

def frames(s, tag):
    for f in ("wFallFrCounter", "regularFrame", "wFallFrCounter2", "slowFrame", "rainFrameCounter", "rainFrameForeground",
              "rainFrameBackground", "lavaRainFrameCounter", "lavaRainFrameForeground", "lavaRainFrameBackground",
              "snowFrameCounter", "snowFrameForeground"):
        unstash(s, SL_WM); rfield(s, "%s.%s" % (tag, f), f, "i32")
FRAME_FIELDS = ["wFallFrCounter", "regularFrame", "wFallFrCounter2", "slowFrame", "rainFrameCounter", "rainFrameForeground",
                "rainFrameBackground", "lavaRainFrameCounter", "lavaRainFrameForeground", "lavaRainFrameBackground",
                "snowFrameCounter", "snowFrameForeground"]

def set_frames(s, d):
    """sets WaterfallManager frame counters (REGSETF i32)"""
    for f, v in d.items():
        unstash(s, SL_WM); regsetf(s, f, "i32", v)

# ---- CPU-only TileBatch ------------------------------------------------------------------------------------------------
def install_tilebatch(s):
    uninit(s, TB + TS); stash(s, SL_TB)
    for field, aq, n in (("_spriteDataQueue", TB + "+SpriteData" + TS, 2048), ("_spriteTextures", "Microsoft.Xna.Framework.Graphics.Texture2D" + FNA, 2048),
                         ("_batchData", TB + "+DataSlice" + TS, 2048), ("_batches", TB + "+LayerBatch" + TS, 2048),
                         ("_batchLookupCache", TB + "+RecentLayerCacheEntry" + TS, 2048),
                         ("_passTextures", "Microsoft.Xna.Framework.Graphics.Texture2D" + FNA, 512)):
        newarr(s, aq, n); stash(s, SL_TMP); unstash(s, SL_TB); regsetslot(s, field, SL_TMP)
    newreg(s, "System.Collections.Generic.Dictionary`2[[%s+LayerBatchKey%s],[System.Int32, mscorlib]], mscorlib" % (TB, TS)); stash(s, SL_TMP)
    unstash(s, SL_TB); regsetslot(s, "_batchLookup", SL_TMP)
    newreg(s, "System.Collections.Generic.Dictionary`2[[Microsoft.Xna.Framework.Graphics.Texture2D%s],[System.UInt16, mscorlib]], mscorlib" % FNA); stash(s, SL_TMP)
    unstash(s, SL_TB); regsetslot(s, "_textureIdLookup", SL_TMP)
    staticsetslot(s, "Terraria.Main" + TS, "tileBatch", SL_TB)

def install_textures(s):
    """waterfallTexture[i] = Asset<Texture2D> { Value = Texture2D { Width = 1000 + i } }"""
    for i in range(28):
        uninit(s, "Microsoft.Xna.Framework.Graphics.Texture2D" + FNA); regsetf(s, "<Width>k__BackingField", "i32", 1000 + i); stash(s, SL_TEX)
        uninit(s, "ReLogic.Content.Asset`1[[Microsoft.Xna.Framework.Graphics.Texture2D%s]], ReLogic" % FNA); stash(s, SL_ASSET)
        regsetslot(s, "<Value>k__BackingField", SL_TEX)
        unstash(s, SL_WM); regf2(s, "waterfallTexture"); arrsetslot(s, SL_ASSET, i)

def install_light(s, x0, y0, w, h, light):
    """Lighting._activeEngine (the LightingEngine that Lighting.Initialize made) reads a synthetic map over (x0, y0, w, h):
    light(x, y) -> (r, g, b) floats; GlobalBrightness = 1"""
    newreg(s, "Terraria.Graphics.Light.LightMap" + TS); stash(s, SL_LM)
    callreg(s, "lm.size", "SetSize", [("i32", w), ("i32", h)])
    for i in range(w):
        for j in range(h):
            r, g, b = light(x0 + i, y0 + j)
            box_vec3(s, r, g, b); stash(s, SL_TMP); unstash(s, SL_LM)
            callreg(s, "lm.set", "set_Item", [("i32", i), ("i32", j), ("slot", SL_TMP)])
    sf2reg(s, "Terraria.Lighting", "_activeEngine"); stash(s, SL_LE)
    regsetslot(s, "_activeLightMap", SL_LM)
    box_rect(s, x0, y0, w, h); stash(s, SL_TMP); unstash(s, SL_LE); regsetslot(s, "_activeProcessedArea", SL_TMP)
    box_f32(s, 1.0); stash(s, SL_TMP); staticsetslot(s, "Terraria.Lighting" + TS, "<GlobalBrightness>k__BackingField", SL_TMP)

def set_liquid_alpha(s, alphas):
    """Main.liquidAlpha[i] = alphas[i] (float[])"""
    for i, a in enumerate(alphas):
        box_f32(s, a); stash(s, SL_TMP); sf2reg(s, "Terraria.Main", "liquidAlpha"); arrsetslot(s, SL_TMP, i)

SD_FIELDS = [("Source", "X"), ("Source", "Y"), ("Source", "Z"), ("Source", "W"), ("Destination", "X"), ("Destination", "Y"),
             ("Destination", "Z"), ("Destination", "W"), ("Origin", "X"), ("Origin", "Y")]
def read_tilebatch(s, tag, n_sprites, n_batches, n_slices):
    for f in ("_queuedSpriteCount", "_batchCount", "_batchDataCount", "_passTextureCount", "_layeredSortingEnabled"):
        unstash(s, SL_TB); rfield(s, "%s.%s" % (tag, f), f, "bool" if f == "_layeredSortingEnabled" else "i32")
    for i in range(n_batches):
        for f, k in (("LayerStack", "u32"), ("Texture", "u16"), ("Head", "i32"), ("Tail", "i32"), ("Length", "i32"), ("NextSprite", "i32")):
            unstash(s, SL_TB); regf2(s, "_batches"); arridx(s, i); rfield(s, "%s.b%d.%s" % (tag, i, f), f, k)
    for i in range(n_slices):
        for f in ("Start", "Length", "Next"):
            unstash(s, SL_TB); regf2(s, "_batchData"); arridx(s, i); rfield(s, "%s.d%d.%s" % (tag, i, f), f, "i32")
    for i in range(n_sprites):
        unstash(s, SL_TB); regf2(s, "_spriteDataQueue"); arridx(s, i); stash(s, SL_TMP)
        for a, b in SD_FIELDS:
            unstash(s, SL_TMP); regf2(s, a); rfield(s, "%s.s%d.%s%s" % (tag, i, a, b), b, "f32")
        for c in ("TopLeftColor", "TopRightColor", "BottomLeftColor", "BottomRightColor"):
            unstash(s, SL_TMP); regf2(s, "Colors"); regf2(s, c); rfield(s, "%s.s%d.%s" % (tag, i, c), "packedValue", "u32")
        unstash(s, SL_TMP); rfield(s, "%s.s%d.Rotation" % (tag, i), "Rotation", "f32")
        unstash(s, SL_TMP); rfield(s, "%s.s%d.Effects" % (tag, i), "Effects", "i32")

def read_pass_texture_widths(s, tag, n):
    for i in range(n):
        unstash(s, SL_TB); regf2(s, "_passTextures"); arridx(s, i); rfield(s, "%s.pt%d" % (tag, i), "<Width>k__BackingField", "i32")
