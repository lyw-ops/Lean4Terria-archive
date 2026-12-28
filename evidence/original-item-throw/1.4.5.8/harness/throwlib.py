"""Manual item drop on vanilla 1.4.5.8: a local Classic player on a read-only seed42 copy (isolated HOME), driven
frame by frame through the native input path. Per frame, in vanilla order:
  PLAYER  Main.SwapRandom("UpdatePlayers"); [optional Main.rand = new UnifiedRandom(seed)]; PlayerInput Triggers
          (Throw, Hotbar#, Left/Right, ...); Main.mouseRight / mouseRightRelease / playerInventory / drawingPlayerChat as
          Main.DoUpdate would leave them; Main.player[1].Update(1)  -> dropItemCheck, GrabItems ...
          snapshot "p": player, inventory 0..58, Main.mouseItem, tracked world items
  ITEMS   Main.SwapRandom("UpdateItems"); Main.instance.UpdateWorld_Items()   -> snapshot "i": tracked world items
  DRAW    player.mouseInterface = false
Fixtures (inventory slots, prefixes, favorites, cursor item, liquids, pre-filled world items) are written through
vanilla calls before frame 1."""
import json, struct
from sortlib import *
from projlib import regfield

PFIELDS = [("position", "vec2"), ("velocity", "vec2"), ("direction", "i32"), ("itemAnimation", "i32"), ("itemAnimationMax", "i32"),
           ("itemTime", "i32"), ("reuseDelay", "i32"), ("controlThrow", "bool"), ("releaseThrow", "bool"), ("noThrow", "i32"),
           ("delayUseItem", "bool"), ("controlUseItem", "bool"), ("releaseUseTile", "bool"), ("JustDroppedAnItem", "bool"),
           ("width", "i32"), ("height", "i32")]
IFIELDS = [("position", "vec2"), ("velocity", "vec2"), ("wet", "bool"), ("lavaWet", "bool"), ("honeyWet", "bool"),
           ("shimmerWet", "bool"), ("timeSinceItemSpawned", "i32"), ("grabDelayTime", "i32"), ("grabDelayPlayer", "i32"),
           ("enemyGrabDelayTime", "i32"), ("beingGrabbed", "bool"), ("playerIndexTheItemIsReservedFor", "i32")]
KEYMAP = {"throw": "Throw", "left": "Left", "right": "Right", "jump": "Jump"}

def setliquid(s, x, y, amount, kind=0): s.b += bytes([84]) + struct.pack("<iiBB", x, y, amount, kind)
def seedrand(s, seed): s.b += bytes([57]) + struct.pack("<i", seed)
def item_reg(s, i): sf2reg(s, "Terraria.Main", "item"); regidx(s, i)
def inv_reg(s, k): player_reg(s); regf(s, "inventory"); regidx(s, k)

def world_item(s, tag, i, full=True):
    item_reg(s, i); s.callm2("%s.%d.active" % (tag, i), "reg", "get_active", [], ret="bool")
    item_reg(s, i); s.callm2("%s.%d.type" % (tag, i), "reg", "get_type", [], ret="i32")
    item_reg(s, i); s.callm2("%s.%d.stack" % (tag, i), "reg", "get_stack", [], ret="i32")
    item_reg(s, i); s.callm2("_in", "reg", "get_inner", [], ret="reg"); regfield(s, "%s.%d.prefix" % (tag, i), "prefix", "u8")
    fields = IFIELDS if full else [("position", "vec2"), ("timeSinceItemSpawned", "i32")]
    for f, k in fields: item_reg(s, i); regfield(s, "%s.%d.%s" % (tag, i, f), f, k)

def inventory(s, tag):
    s.dumpinv(tag + ".inv")
    for k in range(59): inv_reg(s, k); regfield(s, "%s.fav.%d" % (tag, k), "favorited", "bool")
    s.mouseitem(tag + ".mouse")
    sf2reg(s, "Terraria.Main", "mouseItem"); regfield(s, tag + ".mousefav", "favorited", "bool")
    s.callm2(tag + ".sel", "player", "get_selectedItem", [], ret="i32")
    for f, k in PFIELDS: s.getf("%s.pl.%s" % (tag, f), "player", f, k)
    s.gets(tag + ".mrr", "Terraria.Main", "mouseRightRelease", "bool")

def setup(s, sc):
    s.setf("player", "releaseThrow", "bool", sc.get("releaseThrow", True))   # = state after any frame without Throw
    for a in sc.get("inv", []):           # [slot, type, stack, prefix, favorite]
        k, t, n = a[0], a[1], a[2]
        s.setinv(k, t, n)
        if len(a) > 3 and a[3]: s.invprefix("_pf", k, a[3]); inv_reg(s, k); regsetf(s, "stack", "i32", n)
        if len(a) > 4 and a[4]: inv_reg(s, k); regsetf(s, "favorited", "bool", True)
    if sc.get("mouse"):
        t, n = sc["mouse"][0], sc["mouse"][1]
        s.setmouse(t, n)
        if len(sc["mouse"]) > 2 and sc["mouse"][2]:
            sf2reg(s, "Terraria.Main", "mouseItem"); s.callm2("_mp", "reg", "Prefix", [("i32", sc["mouse"][2])], ret="bool")
            sf2reg(s, "Terraria.Main", "mouseItem"); regsetf(s, "stack", "i32", n)
        if len(sc["mouse"]) > 3 and sc["mouse"][3]: sf2reg(s, "Terraria.Main", "mouseItem"); regsetf(s, "favorited", "bool", True)
    for t in sc.get("tiles", []): s.tile(t)
    for x, y, a, k in sc.get("liquids", []): setliquid(s, x, y, a, k)
    if sc.get("liquids"):   # fixture: lava contact would call Hurt -> CombatText (client-only); Obsidian Skin buff
        s.callm2("_ob", "player", "AddBuff", [("i32", 1), ("i32", 100000), ("bool", True)])   # Obsidian Skin
    if "player" in sc:
        px, py = sc["player"]
        s.setf("player", "position", "vec2", (px, py)); s.setf("player", "oldPosition", "vec2", (px, py))
        s.setf("player", "velocity", "vec2", (0.0, 0.0)); s.setf("player", "fallStart", "i32", int(py / 16))
    if "noThrow" in sc: s.setf("player", "noThrow", "i32", sc["noThrow"])
    if "seedWorld" in sc: seedrand(s, sc["seedWorld"])
    for k, w in enumerate(sc.get("world", [])):  # [x, y, type, stack, age]
        x, y, t, n, age = w[:5]
        s.callm2("_ni%d" % k, "static", "NewItem", [("null", None), ("i32", x), ("i32", y), ("i32", 0), ("i32", 0), ("i32", t), ("i32", n),
                 ("null", None), ("null", None), ("null", None), ("null", None), ("null", None)], ret="i32", static_type="Terraria.Item")
        item_reg(s, k); regsetf(s, "timeSinceItemSpawned", "i32", age)
        if len(w) > 5 and w[5]: item_reg(s, k); s.callm2("_in", "reg", "get_inner", [], ret="reg"); s.callm2("_wp", "reg", "Prefix", [("i32", w[5])], ret="bool")
    for k in sc.get("air", []): item_reg(s, k); s.callm2("_air", "reg", "TurnToAir", [])

def run_scenario(sc):
    s = base()
    s.clear_items()
    setup(s, sc)
    tracked = sc.get("track", list(range(6)))
    full_table = bool(sc.get("world"))
    if full_table:
        for i in range(401): world_item(s, "w0", i, full=False)
    inventory(s, "f0")
    for i in tracked: world_item(s, "f0.wi", i)
    for n, fr in enumerate(sc["frames"], 1):
        s.swap("UpdatePlayers")
        if "seed" in fr: seedrand(s, fr["seed"])
        s.keys({KEYMAP.get(k, k) for k in fr.get("keys", [])})
        s.setf("Main", "screenPosition", "vec2", (0.0, 0.0))
        s.setf("Main", "mouseRight", "bool", fr.get("mouseRight", False))
        s.setf("Main", "mouseRightRelease", "bool", fr.get("mouseRightRelease", not fr.get("mouseRight", False)))
        s.setf("Main", "playerInventory", "bool", fr.get("inventory", False))
        s.setf("Main", "drawingPlayerChat", "bool", fr.get("chat", False))
        if "mouseInterface" in fr: s.setf("player", "mouseInterface", "bool", fr["mouseInterface"])
        if fr.get("direct"): s.callm2("_dic", "player", "dropItemCheck", [])   # dropItemCheck alone: no Player.Update draws first
        else: s.calli("Update", WHO)
        inventory(s, "f%d" % n)
        for i in tracked: world_item(s, "f%d.wp" % n, i)
        if full_table and n == 1:
            for i in range(401): world_item(s, "w1", i, full=False)
        s.swap("UpdateItems"); s.callm("ui", "maininst", "UpdateWorld_Items", [])
        for i in tracked: world_item(s, "f%d.wi" % n, i)
        s.setf("player", "mouseInterface", "bool", False)
    res, _ = run("throw_" + sc["name"], s)
    return parse(res, sc, tracked, full_table)

def bits(x): return struct.unpack("<I", struct.pack("<f", x))[0]

def parse(res, sc, tracked, full_table):
    r = {}
    for t, v in res: r[t] = v
    def item(tag, i, full=True):
        g = lambda f: r["%s.%d.%s" % (tag, i, f)]
        o = dict(slot=i, active=g("active")["ret"], type=g("type")["ret"], stack=g("stack")["ret"], prefix=g("prefix"))
        for f, k in (IFIELDS if full else [("position", "vec2"), ("timeSinceItemSpawned", "i32")]):
            v = g(f)
            o[f] = [bits(v[0]), bits(v[1])] if k == "vec2" else v
        return o
    def inv(tag):
        slots = r[tag + ".inv"]
        out = [[k, t, n, p, int(r["%s.fav.%d" % (tag, k)])] for k, (t, n, p) in enumerate(slots) if t or n]
        m = r[tag + ".mouse"]
        pl = {}
        for f, k in PFIELDS:
            v = r["%s.pl.%s" % (tag, f)]
            pl[f] = [bits(v[0]), bits(v[1])] if k == "vec2" else v
        return dict(inventory=out, mouse=[m[0], m[1], m[2], int(r[tag + ".mousefav"])], selected=r[tag + ".sel"]["ret"],
                    player=pl, mouseRightRelease=r[tag + ".mrr"])
    out = dict(scenario=sc, initial=dict(inv("f0"), items=[item("f0.wi", i) for i in tracked]), frames=[])
    for n in range(1, len(sc["frames"]) + 1):
        out["frames"].append(dict(inv("f%d" % n), afterPlayer=[item("f%d.wp" % n, i) for i in tracked],
                                  afterItems=[item("f%d.wi" % n, i) for i in tracked]))
    if full_table:
        out["worldBefore"] = [item("w0", i, False) for i in range(401)]
        out["worldAfterThrow"] = [item("w1", i, False) for i in range(401)]
    return out
