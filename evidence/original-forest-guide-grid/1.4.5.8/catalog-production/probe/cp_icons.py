#!/usr/bin/env python3
"""Vanilla ItemSlot.DrawItemIcon for every item the crafting grid can show, recorded sprite by sprite in the grid
round's private host (client asset state: every Texture2D XNB as a sized stand-in, the real AssetInitializer.LoadTextures).

usage: cp_icons.py FIRST LAST   (indices into the reachable item list) -> ../work/icons_FIRST_LAST.json

Per item (a fresh Main.mouseItem, SetDefaults(t), stack 1):
  * state 0 (Main..cctor start values) x {White, NewCraftingUI.DisabledSlotColor} at context 41, scale 0.85;
  * for every item whose icon is not the plain generic path (GetAlpha special type, GetItemLight special,
    ItemIconPulse, glow mask, TrapSigned / DrawUnsafeIndicator, non-vertical animation, 5644, 5669, boss bag):
    states 1 .. 3 x contexts {41 @0.85, 7 @0.7225, 43 @0.6375} x {White, DisabledSlotColor}.
A state sets the globals the icon reads: Main.DiscoR/G/B, Main.gFade, Main.essScale, LocalPlayer.miscCounter,
Main.GlobalTimeWrappedHourly."""
import sys, os, json, re
CP_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, CP_HERE)
GRID_PROBE = os.path.normpath(os.path.join(CP_HERE, "..", "..", "probe"))
sys.path.insert(0, GRID_PROBE); os.chdir(GRID_PROBE)
import cp_order  # noqa: F401
from gg_capture import *  # noqa: E402
OUT = os.path.normpath(os.path.join(CP_HERE, "..", "work"))
REPO = os.path.normpath(os.path.join(CP_HERE, "..", "..", "..", "..", ".."))

STATES = [
    dict(discoR=255, discoG=0, discoB=0, gFade=0, essScale=1.0, misc=0, gt=0.0),
    dict(discoR=37, discoG=200, discoB=90, gFade=133, essScale=0.83, misc=47, gt=12.5),
    dict(discoR=0, discoG=255, discoB=255, gFade=101, essScale=0.7, misc=299, gt=2999.9),
    dict(discoR=128, discoG=64, discoB=7, gFade=150, essScale=0.9512, misc=152, gt=1.0),
]
CONTEXTS = [(41, 0.85), (7, 0.7225), (43, 0.6375)]
GETALPHA = [(51, 51), (58, 58), (75, 75), (119, 122), (184, 184), (198, 203), (217, 220), (501, 502), (520, 522),
            (547, 549), (575, 575), (671, 671), (757, 757), (787, 787), (1260, 1260), (1306, 1306), (1326, 1326),
            (1332, 1332), (1446, 1446), (1506, 1508), (1543, 1545), (1572, 1572), (1734, 1735), (1826, 1826),
            (1867, 1868), (2763, 2765), (2782, 2786), (3065, 3065), (3191, 3191), (3453, 3459), (3522, 3522),
            (3580, 3580), (3764, 3769), (3822, 3822), (3858, 3858), (4143, 4143), (4258, 4259), (4354, 4354),
            (4377, 4378), (4389, 4389), (4956, 4956), (4988, 4988), (5043, 5043), (5127, 5128), (5335, 5335),
            (5535, 5536), (5669, 5671), (6155, 6155), (6173, 6173)]

def reachable():
    """OriginalForestGuideCraftGridCatalog.itemTypes: recipe create items, ingredients, recipe-group members"""
    d = open(os.path.join(REPO, "Lean4Terria", "OriginalRecipeCatalog", "Data.lean")).read().replace("\\n", "\n")
    s = set()
    for line in d.splitlines():
        w = line.split()
        if not w: continue
        if w[0] == "R":
            n = int(w[7]); s.add(int(w[2]))
            for k in range(n): s.add(int(w[8 + 2 * k]))
        elif w[0] == "G":
            n = int(w[4]); m = int(w[5 + n])
            s.update(int(x) for x in w[5:5 + n]); s.update(int(x) for x in w[6 + n:6 + n + m])
    s.discard(0)
    return sorted(s)

def data():
    d = open(os.path.join(REPO, "Lean4Terria", "OriginalForestGuideCraftGridCatalog", "Data.lean")).read().replace("\\n", "\n")
    items, sets, redirect = {}, {}, {}
    for line in d.splitlines():
        w = line.split()
        if not w: continue
        if w[0] == "I": items[int(w[1])] = dict(x.split("=", 1) for x in w[4:])
        elif w[0] == "S": sets[w[1]] = set(map(int, w[2:]))
        elif w[0] == "R": redirect[int(w[1])] = int(w[2])
    return items, sets, redirect

def special(t, items, sets, redirect):
    t = redirect.get(t, t)
    f = items.get(t, {})
    return (any(a <= t <= b for a, b in GETALPHA) or t in (662, 663, 5444, 5450, 5643, 5128, 5644, 5669, 46, 3779,
            5462, 5146) or t in sets["itemIconPulse"] or t in sets["trapSigned"] or t in sets["drawUnsafeIndicator"]
            or t in sets["bossBag"] or "glowMask" in f or "animKind" in f)

def state(s, st):
    for f, k in (("DiscoR", "discoR"), ("DiscoG", "discoG"), ("DiscoB", "discoB")): s.setf("Main", f, "i32", st[k])
    s.setf("Main", "gFade", "u8", st["gFade"])
    s.setf("Main", "essScale", "f32", st["essScale"])
    s.setf("Main", "GlobalTimeWrappedHourly", "f32", st["gt"])
    s.setf("player", "miscCounter", "i32", st["misc"])

def main():
    items, sets, redirect = data()
    if sys.argv[1] == "count":
        r = reachable(); print(len(r), sum(1 for t in r if special(t, items, sets, redirect))); return
    if sys.argv[1] == "extra":
        # every special-path type no recipe reaches (the remaining GetAlpha / GetItemLight / glow branches)
        reach = set(reachable())
        ts = sorted(t for t in range(1, 6196) if t not in reach and t not in redirect and special(t, items, sets, redirect))
        first, last = "extra", len(ts)
    else:
        first, last = int(sys.argv[1]), int(sys.argv[2])
        ts = reachable()[first:last + 1]
    s, world = setup("cpc")
    newobj(s, "Microsoft.Xna.Framework.Vector2, FNA", [("f32", 100.5), ("f32", 200.25)]); stash(s, 43)
    newobj(s, "Microsoft.Xna.Framework.Color, FNA", [("i32", 255), ("i32", 255), ("i32", 255), ("i32", 255)]); stash(s, 44)
    sf2reg(s, "Terraria.GameContent.UI.NewCraftingUI", "DisabledSlotColor"); stash(s, 45)
    plan = []
    for t in ts:
        runs = [(0, 41, 0.85)] + ([(k, c, sc) for k in (1, 2, 3) for c, sc in CONTEXTS] if special(t, items, sets, redirect) else [])
        s.setmouse(t, 1); sf2reg(s, "Terraria.Main", "mouseItem"); stash(s, 42)
        for k, ctx, sc in runs:
            state(s, STATES[k])
            for col, slot in (("white", 44), ("disabled", 45)):
                tag = "t%d.s%d.c%d.%s" % (t, k, ctx, col)
                reset_spritebatch(s, 10)
                callstatic_aq(s, tag + ".ret", "Terraria.UI.ItemSlot, TerrariaServer", "DrawItemIcon",
                              [("slot", 42), ("i32", ctx), ("slot", 10), ("slot", 43), ("f32", sc), ("f32", 32.0), ("slot", slot), ("f32", 1.0), ("bool", False)], ret="f32")
                unstash(s, 10); sbdump(s, tag + ".sprites")
                plan.append(dict(t=t, state=k, ctx=ctx, scale=sc, color=col, tag=tag))
    state(s, STATES[0])
    s.setmouse(0, 0)
    res, log = run_named("cpc", s); os.remove(world)
    out = dict((t, v["ret"] if isinstance(v, dict) and "ret" in v else v) for t, v in res)
    json.dump(dict(states=STATES, runs=plan, res={k: v for k, v in out.items() if k.startswith("t")}),
              open(os.path.join(OUT, "icons_%s_%s.json" % (first, last)), "w"))
    print(len(ts), "items,", len(plan), "draws")

main()
