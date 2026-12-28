#!/usr/bin/env python3
"""Vanilla ItemSlot.Draw for the inventory, hotbar, coin, ammo and cursor contexts, recorded sprite by sprite in the
grid round's private Mono host (client asset state: sized stand-ins for every Texture2D XNB, the real
AssetInitializer.LoadTextures / LoadFonts; client start-up order of ../../probe/cp_order.py).

usage: inv_capture.py capture -> ../work/inv.json, ../cases/inv.txt
       inv_capture.py data    -> ../work/invdata.json (per item type: Item.potion, Item.DD2Summon after SetDefaults;
                                 CoinSlot key tables) -> ../cases/invdata.txt

The local player's inventory is filled per scenario with Player.inventory[i].SetDefaults(type) and stack; one call is
ItemSlot.Draw(spriteBatch, player.inventory, context, slot, position, lightColor) (context 21: the ref-Item overload with
Main.mouseItem, Main.DoGlowingMouseItemDraw = true, as DrawInterface_38_MouseCarriedObject does), with
Main.inventoryScale set first. Coin slots: CoinSlot.UpdateSlotAnims() once per frame (DrawInterface), then the draws.
Each record: the inputs (context, slot, position, scale, light colour, the icon globals, the player's potion delays, the
whole 59-slot inventory) and every sprite (16 SpriteInfo fields) in order."""
import sys, os, json, struct
HERE = os.path.dirname(os.path.abspath(__file__))
INV = os.path.normpath(os.path.join(HERE, ".."))
CP = os.path.normpath(os.path.join(INV, ".."))
GRID_PROBE = os.path.normpath(os.path.join(CP, "..", "probe"))
sys.path.insert(0, os.path.join(CP, "probe")); sys.path.insert(0, GRID_PROBE); os.chdir(GRID_PROBE)
import cp_order  # noqa: F401
from gg_capture import *  # noqa: E402,F401,F403
from craftlib import sets
f2b = lambda x: struct.unpack("<I", struct.pack("<f", x))[0]

STATES = [dict(discoR=255, discoG=0, discoB=0, gFade=0, essScale=1.0, misc=0, gt=0.0),
          dict(discoR=0, discoG=255, discoB=255, gFade=101, essScale=0.7, misc=299, gt=2999.9)]
POS = (120.5, 260.25)

def set_state(s, st):
    for f, k in (("DiscoR", "discoR"), ("DiscoG", "discoG"), ("DiscoB", "discoB")): s.setf("Main", f, "i32", st[k])
    s.setf("Main", "gFade", "u8", st["gFade"]); s.setf("Main", "essScale", "f32", st["essScale"])
    s.setf("Main", "GlobalTimeWrappedHourly", "f32", st["gt"]); s.setf("player", "miscCounter", "i32", st["misc"])

def inv_reg(s): player_reg(s); regf(s, "inventory")

def color(s, slot, c):
    newobj(s, "Microsoft.Xna.Framework.Color, FNA", [("i32", c[0]), ("i32", c[1]), ("i32", c[2]), ("i32", c[3])]); stash(s, slot)

class Rec:
    def __init__(self): self.rows = []; self.inv = {}; self.fav = set(); self.delays = (0, 0, 0)

def scenario_items():
    # (slot, type, stack, favorited)
    inv = [(0, 520, 12, False), (1, 3456, 1, False), (2, 23, 30, False), (3, 3665, 2, False), (4, 5363, 99, False),
           (5, 662, 5, False), (7, 71, 50, False), (8, 2786, 1, False), (9, 4, 1, True), (10, 575, 999, False),
           (11, 1508, 3, False), (12, 3858, 1, False), (13, 5146, 1, False), (20, 5644, 1, False), (21, 6148, 1, False),
           (22, 5670, 1, False), (23, 1, 1, False), (24, 1446, 1, False), (25, 3580, 7, False), (30, 9, 9999, True),
           (31, 74, 3, False), (32, 547, 1, False)]
    return inv

def capture():
    s, world = setup("cpv")
    rows = []
    newobj(s, "Microsoft.Xna.Framework.Vector2, FNA", [("f32", POS[0]), ("f32", POS[1])]); stash(s, 43)
    color(s, 44, (0, 0, 0, 0))                                         # default(Color): ItemSlot.Draw uses White
    inv_reg(s); stash(s, 45)
    state = {"inv": {}, "fav": set(), "delays": (0, 0, 0), "selected": 0}
    def setinv(slot, typ, n, fav=False):
        s.setinv(slot, typ, n)
        inv_reg(s); regidx(s, slot); regsetf(s, "favorited", "bool", fav)
        if typ: state["inv"][slot] = (typ, n)
        else: state["inv"].pop(slot, None)
        (state["fav"].add if fav else state["fav"].discard)(slot)
    def delays(p, pt, m):
        s.setf("player", "potionDelay", "i32", p); s.setf("player", "potionDelayTime", "i32", pt)
        s.setf("player", "manaPotionDelay", "i32", m); state["delays"] = (p, pt, m)
    def draw(kind, ctx, slot, scale, light, st, frame=0, cursor=False):
        tag = "d%d" % len(rows)
        s.setf("Main", "inventoryScale", "f32", scale)
        set_state(s, STATES[st])
        if light is None: lslot = 44
        else: color(s, 46, light); lslot = 46
        reset_spritebatch(s, 10)
        if cursor:
            sets(s, "Terraria.Main", "DoGlowingMouseItemDraw", "bool", True)
            sf2reg(s, "Terraria.Main", "mouseItem"); stash(s, 47)
            callstatic_aq(s, tag + ".call", "Terraria.UI.ItemSlot, TerrariaServer", "Draw",
                          [("slot", 10), ("slot", 47), ("i32", 21), ("slot", 43), ("slot", lslot)])
            sets(s, "Terraria.Main", "DoGlowingMouseItemDraw", "bool", False)
        else:
            callstatic_aq(s, tag + ".call", "Terraria.UI.ItemSlot, TerrariaServer", "Draw",
                          [("slot", 10), ("slot", 45), ("i32", ctx), ("i32", slot), ("slot", 43), ("slot", lslot)])
        unstash(s, 10); sbdump(s, tag + ".sprites")
        rows.append(dict(tag=tag, kind=kind, ctx=ctx, slot=slot, scale=scale, light=light, state=st, frame=frame,
                         inv=sorted(state["inv"].items()), fav=sorted(state["fav"]), delays=state["delays"],
                         mouse=state.get("mouse")))
    for slot in range(59): s.setinv(slot, 0, 0)
    # A. inventory (context 0)
    for slot, t, n, fav in scenario_items(): setinv(slot, t, n, fav)
    for st in (0, 1):
        for scale in (0.85, 0.6):
            for slot in list(range(0, 14)) + [20, 21, 22, 23, 24, 25, 30, 31, 32, 40]:
                draw("inventory", 0, slot, scale, None, st)
    # B. hotbar (context 13): counts from the whole inventory, light colour and scale per slot, potion delays
    for slot in range(59): setinv(slot, 0, 0)
    for slot, t, n in ((0, 39, 1), (1, 2289, 1), (2, 832, 1), (3, 509, 1), (4, 28, 5), (5, 189, 3), (6, 3818, 1),
                       (7, 520, 12), (8, 71, 40), (20, 9, 250), (21, 2002, 7), (22, 530, 120), (23, 3822, 30),
                       (54, 40, 300), (55, 47, 20), (30, 40, 99), (31, 2675, 3)):
        setinv(slot, t, n)
    for st in (0, 1):
        for d in ((0, 0, 0), (1200, 3600, 120)):
            delays(*d)
            for slot in range(10):
                scale = (1.0, 0.75, 0.8, 0.95, 0.75, 0.9, 1.0, 0.85, 0.75, 0.75)[slot]
                a = hotbar_alpha(scale)
                draw("hotbar", 13, slot, scale, (255, 255, 255, a), st)
    delays(0, 0, 0)
    # C. coins (context 1): CoinSlot.UpdateSlotAnims once per frame, stacks changed on some frames
    for slot in range(59): setinv(slot, 0, 0)
    coins = {50: (71, 50), 51: (72, 1), 52: (73, 2), 53: (74, 1)}
    for slot, (t, n) in coins.items(): setinv(slot, t, n)
    events = {5: (50, 71, 51), 18: (51, 72, 4), 30: (52, 0, 0), 44: (53, 74, 2), 60: (52, 73, 1), 75: (50, 71, 1)}
    for frame in range(100):
        if frame in events:
            sl, t, n = events[frame]; setinv(sl, t, n)
        callstatic_aq(s, "anims", "Terraria.UI.CoinSlot, TerrariaServer", "UpdateSlotAnims", [])
        for slot in (50, 51, 52, 53):
            draw("coins", 1, slot, 0.6, None, 0, frame=frame)
    # D. ammo (context 2)
    for slot, t, n in ((54, 40, 250), (55, 97, 1), (56, 0, 0), (57, 3104, 7)): setinv(slot, t, n)
    for slot in (54, 55, 56, 57):
        draw("ammo", 2, slot, 0.6, None, 1)
    # E. the cursor item (context 21, ref Main.mouseItem, inventoryScale = cursorScale)
    for t, n in ((520, 12), (71, 77), (3665, 1), (23, 2), (5670, 1), (9, 1), (3456, 9)):
        s.setmouse(t, n); state["mouse"] = (t, n)
        for st in (0, 1):
            for scale in (1.1, 0.9):
                draw("cursor", 21, 0, scale, None, st, cursor=True)
    s.setmouse(0, 0)
    res, log = run_named("cpv", s); os.remove(world)
    flat = dict((t, v["ret"] if isinstance(v, dict) and "ret" in v else v) for t, v in res)
    for r in rows: r["sprites"] = flat[r["tag"] + ".sprites"]
    json.dump(dict(states=STATES, pos=POS, rows=rows), open(os.path.join(INV, "work", "inv.json"), "w"))
    L = ["state %d %d %d %d %d %d %d %d" % (k, st["discoR"], st["discoG"], st["discoB"], st["gFade"], f2b(st["essScale"]),
         st["misc"], f2b(st["gt"])) for k, st in enumerate(STATES)]
    L.append("pos %d %d" % (f2b(POS[0]), f2b(POS[1])))
    for r in rows:
        inv = ",".join("%d:%d:%d" % (k, t, n) for k, (t, n) in r["inv"]) or "-"
        fav = ",".join(map(str, r["fav"])) or "-"
        light = "-" if r["light"] is None else "%d:%d:%d:%d" % tuple(r["light"])
        mouse = "-" if not r["mouse"] or r["ctx"] != 21 else "%d:%d" % tuple(r["mouse"])
        L.append("draw %s %d %d %d %s %d %d %d:%d:%d %s %s %s %d" % (r["kind"], r["ctx"], r["slot"], f2b(r["scale"]), light,
                 r["state"], r["frame"], *r["delays"], inv, fav, mouse, len(r["sprites"])))
        for sp in r["sprites"]: L.append("s %s %s %d %d" % (sp["tex"], " ".join(map(str, sp["f"])), sp["color"], sp["effects"]))
    open(os.path.join(INV, "cases", "inv.txt"), "w").write("\n".join(L) + "\n")
    print(len(rows), "draws,", sum(len(r["sprites"]) for r in rows), "sprites")

def f32(x): return struct.unpack("<f", struct.pack("<f", x))[0]

def hotbar_alpha(scale):
    """GUIHotbarDrawInner IL_01cc: (int)(75f + 150f * hotbarScale[i]) in float32"""
    return int(f32(75.0 + f32(150.0 * f32(scale))))

def data():
    s, world = setup("cpw")
    for t in range(1, 6196):
        s.setmouse(t, 1)
        sf2reg(s, "Terraria.Main", "mouseItem"); regf(s, "potion"); regval(s, "i%d.potion" % t, "bool")
        sf2reg(s, "Terraria.Main", "mouseItem"); regf(s, "DD2Summon"); regval(s, "i%d.dd2" % t, "bool")
        sf2reg(s, "Terraria.Main", "mouseItem"); callreg(s, "fw", "GetFlexibleTileWand", [], ret="reg"); isnull(s, "i%d.noFlex" % t)
    s.setmouse(0, 0)
    for f, n in (("FadeAnimKeys", 21), ("TextAnimKeys", 17), ("JumpAnimKeys", 25)):
        for k in range(n):
            sf2reg(s, "Terraria.UI.CoinSlot", f); regidx(s, k); regval(s, "%s.%d" % (f, k), "f32")
    s.dump_arr("commonCoin", "Terraria.ID.ItemID+Sets", "CommonCoin", "bool")
    res, log = run_named("cpw", s); os.remove(world)
    r = dict((t, v["ret"] if isinstance(v, dict) and "ret" in v else v) for t, v in res)
    flex = [t for t in range(1, 6196) if r["i%d.noFlex" % t] is False]
    if flex:
        s, world = setup("cpw")
        for t in flex:
            s.setmouse(t, 1); sf2reg(s, "Terraria.Main", "mouseItem"); callreg(s, "fw", "GetFlexibleTileWand", [], ret="reg")
            regf(s, "ShowsHoverAmmoIcon"); regval(s, "i%d.flexShows" % t, "bool")
        res, log = run_named("cpw", s); os.remove(world)
        r.update(dict((t, v["ret"] if isinstance(v, dict) and "ret" in v else v) for t, v in res))
    json.dump(r, open(os.path.join(INV, "work", "invdata.json"), "w"))
    L = ["potion " + " ".join(str(t) for t in range(1, 6196) if r["i%d.potion" % t]),
         "dd2Summon " + " ".join(str(t) for t in range(1, 6196) if r["i%d.dd2" % t]),
         "commonCoin " + " ".join(str(t) for t in r["commonCoin"] if isinstance(t, int)),
         "flexibleWand " + " ".join("%d:%d" % (t, int(r["i%d.flexShows" % t])) for t in flex)]
    for f, n in (("FadeAnimKeys", 21), ("TextAnimKeys", 17), ("JumpAnimKeys", 25)):
        L.append("%s %s" % (f, " ".join(str(r["%s.%d" % (f, k)]) for k in range(n))))
    open(os.path.join(INV, "cases", "invdata.txt"), "w").write("\n".join(L) + "\n")
    print(L[0][:80], "|", L[1][:200])

if __name__ == "__main__":
    os.makedirs(os.path.join(INV, "work"), exist_ok=True); os.makedirs(os.path.join(INV, "cases"), exist_ok=True)
    capture() if sys.argv[1] == "capture" else data()
