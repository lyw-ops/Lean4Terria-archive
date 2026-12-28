#!/usr/bin/env python3
"""Guide / Old Man chat panel, vanilla 1.4.5.8, drawn headless through the private Mono host.

usage: cl_capture.py NAME     -> work/NAME.json

Every draw runs the real Main.GUIChatDrawInner -> NPCChatPanel.Draw (PrepareText -> TextDisplayCache.PrepareCache,
PrepareInteractions, the two Chat_Back slices, DrawText, Main.DrawNPCPortrait, DrawNPCChatBottomRightItem, DrawButtons)
with the GPU-free stand-ins of cllib.py, and dumps every SpriteBatch.Draw that FNA's PushSprite queued (texture tag,
source / destination / origin / rotation / depth / colour / effects), plus the state the draw changes.

Inputs per draw: the talk NPC (Old Man type 37 in slot 0, Guide type 22 in slot 1 of the seed-42 world), day or night,
the Guide homeless or housed, the chat text (NPC.GetChat on a seeded Main.rand, or a Guide Help line through
Main.HelpText), the backbuffer size and UI scale (PlayerInput._original* and Main._uiScaleUsed, then the real
PlayerInput.SetZoom_UI), the real mouse position and left button, Main.mouseTextColor, Main.npcChatPortraitFrameCounter.
Portrait mode: Main.DialoguePortraitPreference = 0 (the default and the shipped config: the portrait image).

Pass 1 draws every configuration once with the mouse away and reads the line count, the interaction lines and the
button labels; pass 2 places the mouse on / at the edges of the buttons from those (inputs only) and draws again."""
import sys, json, struct
from cllib import *
import craftlib
decode_extra(craftlib.CStream)

VIEWPORTS = {"v1": (1120, 704, 1.0), "v2": (1920, 1080, 0.79), "v3": (1120, 704, 0.79)}
OLDMAN, GUIDE = 0, 1
f32 = lambda x: struct.unpack("<f", struct.pack("<f", x))[0]

def configs():
    C = []
    for vp in VIEWPORTS:
        for npc, day, homeless, text in ((GUIDE, True, True, ("chat", 101)), (GUIDE, True, False, ("chat", 102)),
                                         (OLDMAN, True, True, ("chat", 103)), (OLDMAN, False, True, ("chat", 104))):
            C.append(dict(vp=vp, npc=npc, day=day, homeless=homeless, text=text, mtc=255, counter=500, time=0.0))
    for h in (0, 20, 99, 1063, 1064):                          # Main.HelpText from helpText h: lines 1, 21, 100, 1064, 1065
        C.append(dict(vp="v1", npc=GUIDE, day=True, homeless=False, text=("help", h), mtc=255, counter=500, time=0.0))
    for c in (0, 1, 40, 79, 80, 119, 120):                    # portrait hop
        C.append(dict(vp="v1", npc=GUIDE, day=True, homeless=False, text=("chat", 105), mtc=255, counter=c, time=0.0))
    for mtc in (190, 223):                                     # Main.mouseTextColor
        C.append(dict(vp="v2", npc=GUIDE, day=True, homeless=False, text=("chat", 106), mtc=mtc, counter=500, time=0.0))
    for t in (0.3, 0.77, 1.6):                                 # Main.GlobalTimeWrappedHourly: the Housing "!" pulse
        C.append(dict(vp="v1", npc=GUIDE, day=True, homeless=True, text=("chat", 107), mtc=255, counter=500, time=t))
    return C

def ui_mouse(target, u):
    """a backbuffer coordinate m with (int)((float)m * (1f / UIScale)) == target (PlayerInput.SetZoom_Scaled)"""
    inv = f32(1.0 / f32(u))
    for m in range(int(target * u) - 3, int(target * u) + 4):
        if int(f32(m * inv)) == target: return m
    return None

def set_text(s, c, tag):
    if c["text"][0] == "chat":
        s.b += bytes([57]) + struct.pack("<i", c["text"][1])          # SEEDRAND: Main.rand = new UnifiedRandom(seed)
        npc_reg(s, c["npc"]); callreg(s, tag + ".getchat", "GetChat", [], ret="reg"); reg2sf(s, "Terraria.Main", "npcChatText")
    else:
        s.setf("Main", "helpText", "i32", c["text"][1]); s.callm2(tag + ".help", "static", "HelpText", [], static_type="Terraria.Main")

def draw(s, c, tag, mouse, left=False, release=True, nbuttons=None):
    W, H, u = VIEWPORTS[c["vp"]]
    s.setf("Main", "dayTime", "bool", c["day"])
    npc_reg(s, GUIDE); regsetf(s, "homeless", "bool", c["homeless"])
    player_reg(s); s.callm2(tag + ".talk", "reg", "SetTalkNPC", [("i32", c["npc"])])
    set_text(s, c, tag)
    s.setf("Main", "mouseTextColor", "u8", c["mtc"])
    s.setf("Main", "npcChatPortraitFrameCounter", "i32", c["counter"])
    s.setf("Main", "GlobalTimeWrappedHourly", "f32", c["time"])
    ui_zoom(s, W, H, u, mouse)
    s.setf("Main", "mouseLeft", "bool", left); s.setf("Main", "mouseLeftRelease", "bool", release)
    player_reg(s); regsetf(s, "mouseInterface", "bool", False)
    reset_spritebatch(s, 10)
    for f, k in (("screenWidth", "i32"), ("screenHeight", "i32"), ("mouseX", "i32"), ("mouseY", "i32")):
        s.gets("%s.in.%s" % (tag, f), "Terraria.Main", f, k)
    sf2reg(s, "Terraria.Main", "npcChatText"); regstr(s, tag + ".in.text")
    npc_reg(s, c["npc"]); callreg(s, tag + ".in.name", "get_GivenOrTypeName", [], ret="str")
    s.callm2(tag + ".draw", "maininst", "GUIChatDrawInner", [])
    unstash(s, 10); sbdump(s, tag + ".sprites")
    player_reg(s); regf(s, "mouseInterface"); regval(s, tag + ".out.mouseInterface", "bool")
    player_reg(s); s.callm2(tag + ".out.talkNPC", "reg", "get_talkNPC", [], ret="i32")
    for f, k in (("mouseLeftRelease", "bool"), ("InGuideCraftMenu", "bool"), ("npcChatPortraitFrameCounter", "i32"),
                 ("npcChatCornerItem", "i32"), ("playerInventory", "bool")):
        s.gets("%s.out.%s" % (tag, f), "Terraria.Main", f, k)
    sf2reg(s, "Terraria.Main", "npcChatText"); regstr(s, tag + ".out.text")
    sf2reg(s, "Terraria.Main", "instance"); regf(s, "_newChatPanel"); regf(s, "_lastHovered"); regval(s, tag + ".out.lastHovered", "i32")
    sf2reg(s, "Terraria.Main", "instance"); regf(s, "_newChatPanel"); regf(s, "_neededInteractionLines"); regval(s, tag + ".out.neededLines", "i32")
    sf2reg(s, "Terraria.Main", "instance"); regf(s, "_newChatPanel"); regf(s, "_textDisplayCache"); callreg(s, tag + ".out.lines", "get_AmountOfLines", [], ret="i32")
    sf2reg(s, "Terraria.Main", "instance"); regf(s, "_newChatPanel"); regf(s, "_interactions"); callreg(s, tag + ".out.nbuttons", "get_Count", [], ret="i32")
    for k in range(nbuttons or 0):
        sf2reg(s, "Terraria.Main", "instance"); regf(s, "_newChatPanel"); regf(s, "_interactions")
        callreg(s, "x", "get_Item", [("i32", k)], ret="reg"); callreg(s, "%s.out.button%d" % (tag, k), "GetText", [], ret="str")
    # reset what a click changed, for the next draw
    s.setf("Main", "InGuideCraftMenu", "bool", False); s.setf("Main", "playerInventory", "bool", False)

def setup(name):
    s, world = build(name)
    sizes, fonts = chat_assets(s)
    recording_spritebatch(s, 10); unstash(s, 10); reg2sf(s, "Terraria.Main", "spriteBatch")
    s.setf("Main", "DialoguePortraitPreference", "i32", 0)
    # the Crafting button opens the grid window (NewCraftingUI) under the default CraftingGridControl = 0, which the
    # server build cannot construct; the click's own effects (InGuideCraftMenu, playerInventory, npcChatText = "") are
    # the same under 1 (the Classic list), so the capture runs with 1
    sets(s, "Terraria.Player+Settings", "CraftingGridControl", "i32", 1)
    return s, world, sizes, fonts

def run(name, s, world):
    res, log = run_named(name, s); os.remove(world)
    return dict((t, v["ret"] if isinstance(v, dict) and "ret" in v else v) for t, v in res)

if __name__ == "__main__":
    name = sys.argv[1]
    C = configs()
    # pass 1: every configuration, mouse away
    s, world, sizes, fonts = setup(name + "_pre")
    for i, c in enumerate(C):
        draw(s, c, "c%d" % i, (2, 2))
    pre = run(name + "_pre", s, world)
    # pass 2: the same draws again, plus the mouse states
    s, world, sizes, fonts = setup(name)
    draws = []
    def add(c, cfg, mouse, left=False, release=True, kind="away", button=None):
        if None in mouse: return            # a UI coordinate no backbuffer pixel maps to at this scale
        tag = "d%d" % len(draws); draw(s, c, tag, mouse, left, release, pre["c%d.out.nbuttons" % cfg])
        draws.append(dict(tag=tag, cfg=cfg, mouse=list(mouse), left=left, release=release, kind=kind, button=button))
    for i, c in enumerate(C):
        add(c, i, (2, 2))
        W, H, u = VIEWPORTS[c["vp"]]
        sw, sh = pre["c%d.in.screenWidth" % i], pre["c%d.in.screenHeight" % i]
        lines, need = pre["c%d.out.lines" % i], pre["c%d.out.neededLines" % i]
        # the button boxes as DrawButtons builds them, from the label sprites of pass 1 (the leftmost glyph of each label
        # row is not needed: boxes follow from the panel and the measured widths, see the Lean module); here only the
        # vertical band and a horizontal sweep are needed to hit and miss every button
        px, py = sw // 2 - 250, 100
        height = 30 + 30 * lines + 30 * need + max(0, 2 * (need - 1))
        by = py + height - 22 * need + max(0, 2 * (need - 1)) - 4
        if c["counter"] != 500 or c["mtc"] != 255 or c["text"][0] == "help" or c["time"] != 0.0: continue
        cy = by + 11
        my = ui_mouse(cy, u)
        # horizontal sweep across the button row in 6-px steps (UI space): hovers every button and the gaps
        for x in range(px + 24, px + 380, 6):
            mx = ui_mouse(x, u)
            if mx is not None and my is not None: add(c, i, (mx, my), kind="sweep")
        # inside the panel but away from the buttons (mouseInterface), and outside it
        add(c, i, (ui_mouse(px + 250, u), ui_mouse(py + 40, u)), kind="panel")
        add(c, i, (ui_mouse(px - 5, u), ui_mouse(py + 40, u)), kind="outside")
        # vertical edges of the button row
        for y in (by - 1, by, by + 21, by + 22):
            add(c, i, (ui_mouse(px + 40, u), ui_mouse(y, u)), kind="edge-y")
    flat = run(name, s, world)
    # pass 3: clicks, the mouse at the middle of each button's hover run in the pass-2 sweep (Housing / Happiness are not
    # clicked: they change the corner item / open the happiness text, outside this panel's layout)
    s, world, sizes, fonts = setup(name + "_click")
    clicks = []
    for i, c in enumerate(C):
        sweep = [d for d in draws if d["cfg"] == i and d["kind"] == "sweep"]
        if not sweep or c["vp"] == "v3": continue
        runs = {}
        for d in sweep:
            h = flat[d["tag"] + ".out.lastHovered"]
            if h >= 0: runs.setdefault(h, []).append(d["mouse"])
        wanted = [0, 1, 2] if c["npc"] == GUIDE else ([0, 1] if not c["day"] else [0])
        for bidx in wanted:
            ms = runs[bidx]; m = ms[len(ms) // 2]
            tag = "k%d" % len(clicks); draw(s, c, tag, tuple(m), True, True, pre["c%d.out.nbuttons" % i])
            clicks.append(dict(tag=tag, cfg=i, mouse=list(m), left=True, release=True, kind="click", button=bidx))
        m = runs[0][0]
        tag = "k%d" % len(clicks); draw(s, c, tag, tuple(m), True, False, pre["c%d.out.nbuttons" % i])
        clicks.append(dict(tag=tag, cfg=i, mouse=list(m), left=True, release=False, kind="held", button=0))
    flat.update(run(name + "_click", s, world))
    draws += clicks
    json.dump(dict(viewports=VIEWPORTS, configs=C, pre={k: v for k, v in pre.items() if not k.endswith(".sprites")},
                   draws=draws, sizes=sizes, flat=flat), open(os.path.join(WORK, name + ".json"), "w"))
    print(len(C), "configurations,", len(draws), "draws,", sum(len(flat[d["tag"] + ".sprites"]) for d in draws), "sprites")
