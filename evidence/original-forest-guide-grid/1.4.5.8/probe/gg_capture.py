#!/usr/bin/env python3
"""Guide crafting grid (NewCraftingUI, Player.Settings.CraftingGridControl = 0, the default), vanilla 1.4.5.8, drawn
headless through the private Mono host.

usage: gg_capture.py NAME      -> work/NAME.json

Per viewport the Guide's Crafting button is pressed for real (Main.NPCChatText_GuideReverseCrafting -> NewCraftingUI.Open;
the UI is closed with NewCraftingUI.Close before the next viewport), then a script of frames runs. One frame is what the
client does for this window: PlayerInput.SetZoom_UI with the backbuffer mouse (UI scale), Main.mouseLeft /
mouseLeftRelease, PlayerInput.ScrollWheelDeltaForUI, player.mouseInterface = false, NewCraftingUI.UpdateUI(gameTime)
(the update pass: hover, clicks, the wheel), then NewCraftingUI.DrawUI(spriteBatch) (the draw pass: UpdateCraftAreaSize,
UpdateText, UpdateContents -> Recipe.UpdateRecipeList, the element tree, the guide / recipe / material slots, the grid
toggle). Recorded per frame: every SpriteBatch.Draw in order (FNA's own Draw -> PushSprite, the 16 sprite fields), and
the state the frame leaves: the selected recipe, Main.focusRecipe, the recipe entries (_recipes: recipe index,
availableIndex; _filteredRecipes), the list's scroll position and clipping rectangle, the hovered item, mouseInterface,
the title, the element rectangles. Inputs that are not mouse: Main.guideItem (test input, as the crafting round's setguide).

Item data the replay needs for the drawn items (texture size from work/tex_sizes.json; Item.color, alpha, glowMask,
Main.itemAnimations) is read from the host for every item type that appears."""
import sys, json, struct
from gglib import *

NCU = "Terraria.GameContent.UI.NewCraftingUI"
PI = "Terraria.GameInput.PlayerInput"
VIEWPORTS = {"v1": (1120, 704, 1.0), "v2": (1920, 1080, 1.0), "v3": (1920, 1080, 1.25)}
f32 = lambda x: struct.unpack("<f", struct.pack("<f", x))[0]

def ui_mouse(target, u):
    """a backbuffer coordinate m with (int)((float)m * (1f / UIScale)) == target (PlayerInput.SetZoom_Scaled)"""
    inv = f32(1.0 / f32(u))
    for m in range(int(target * u) - 3, int(target * u) + 4):
        if int(f32(m * inv)) == target: return m
    return None

def inst(s): sf2reg(s, NCU, "_instance")
def isnull(s, tag): callstatic_aq(s, tag, "System.Object, mscorlib", "Equals", [("reg", None), ("null", None)], ret="bool")
def toint(s, tag): callstatic_aq(s, tag, "System.Convert, mscorlib", "ToInt32", [("reg", None)], ret="i32")

def dims(s, tag, nav, which="GetDimensions"):
    for f in ("X", "Y", "Width", "Height"):
        nav(); callreg(s, "d", which, [], ret="reg"); regf(s, f); regval(s, "%s.%s" % (tag, f), "f32")

ELEMENTS = {
    "state": lambda s: inst(s),
    "root": lambda s: (inst(s), regf(s, "Elements"), callreg(s, "x", "get_Item", [("i32", 0)], ret="reg")),
    "panel": lambda s: (ELEMENTS["root"](s), regf(s, "Elements"), callreg(s, "x", "get_Item", [("i32", 0)], ret="reg")),
    "filters": lambda s: (ELEMENTS["root"](s), regf(s, "Elements"), callreg(s, "x", "get_Item", [("i32", 1)], ret="reg")),
    "text": lambda s: (inst(s), regf(s, "_text")),
    "search": lambda s: (inst(s), regf(s, "_searchBar")),
    "grid": lambda s: (inst(s), regf(s, "_gridContainer")),
    "items": lambda s: (inst(s), regf(s, "_itemGrid")),
}

def state(s, p):
    inst(s); regf(s, "_selectedRecipeIndex"); isnull(s, p + "sel.null")
    inst(s); regf(s, "_selectedRecipeIndex"); toint(s, p + "sel.value")
    s.gets(p + "focusRecipe", "Terraria.Main", "focusRecipe", "i32")
    s.gets(p + "numAvailable", "Terraria.Main", "numAvailableRecipes", "i32")
    s.dump_arr(p + "available", "Terraria.Main", "availableRecipe", "int")
    for f in ("_recipes", "_filteredRecipes"):
        inst(s); regf(s, f); callreg(s, "%s%s.n" % (p, f), "get_Count", [], ret="i32")
    s.gets(p + "inventoryScale", "Terraria.Main", "inventoryScale", "f32")
    player_reg(s); regf(s, "mouseInterface"); regval(s, p + "mouseInterface", "bool")
    sf2reg(s, "Terraria.Main", "HoverItem"); regf(s, "type"); regval(s, p + "hoverItem", "i32")
    sf2reg(s, "Terraria.Main", "hoverItemName"); regstr(s, p + "hoverItemName")
    s.gets(p + "craftingHide", "Terraria.Main", "craftingHide", "bool")
    sf2reg(s, "Terraria.Main", "guideItem"); callstatic_aq(s, p + "guideObject", "System.Runtime.CompilerServices.RuntimeHelpers, mscorlib", "GetHashCode", [("reg", None)], ret="i32")
    for it in ("guideItem", "mouseItem"):
        for g in ("type", "stack"): sf2reg(s, "Terraria.Main", it); regf(s, g); regval(s, "%s%s.%s" % (p, it, g), "i32")
    s.gets(p + "stackSplit", "Terraria.Main", "stackSplit", "i32")
    s.gets(p + "mouseLeftRelease", "Terraria.Main", "mouseLeftRelease", "bool")
    inst(s); regf(s, "_text"); callreg(s, p + "title", "get_Text", [], ret="str")
    callstatic_aq(s, p + "visible", NCU + ", TerrariaServer", "get_Visible", [], ret="bool")
    inst(s); regf(s, "_searchBar"); callreg(s, p + "writing", "get_IsWritingText", [], ret="bool")
    inst(s); regf(s, "_searchBar"); regf(s, "_searchString"); callstatic_aq(s, p + "search", "System.String, mscorlib", "Concat", [("reg", None), ("str", "")], ret="str")
    s.gets(p + "pipsUseGrid", "Terraria.Main", "PipsUseGrid", "bool")
    s.gets(p + "prevent", "Terraria.Main", "_preventCraftingBecauseClickWasUsedToChangeFocusedRecipe", "bool")
    s.gets(p + "writingText", "Terraria.GameInput.PlayerInput", "WritingText", "bool")
    ELEMENTS["items"](s); callreg(s, p + "perLine", "GetItemsPerLine", [], ret="i32")
    for k, nav in ELEMENTS.items():
        dims(s, p + "dim." + k, lambda nav=nav: nav(s))
        dims(s, p + "inner." + k, lambda nav=nav: nav(s), "GetInnerDimensions")
    # the list (the item grid's parent's parent) and its scrollbar
    lst = lambda: (inst(s), regf(s, "_itemGrid"), callreg(s, "x", "get_Parent", [], ret="reg"), callreg(s, "x", "get_Parent", [], ret="reg"))
    dims(s, p + "dim.list", lst); dims(s, p + "inner.list", lst, "GetInnerDimensions")
    lst(); regf(s, "_scrollbar"); callreg(s, p + "view", "get_ViewPosition", [], ret="f32")
    lst(); regf(s, "_scrollbar"); regf(s, "_viewSize"); regval(s, p + "viewSize", "f32")
    lst(); regf(s, "_scrollbar"); regf(s, "_maxViewSize"); regval(s, p + "maxViewSize", "f32")
    lst(); regf(s, "_scrollbar"); regf(s, "_isDragging"); regval(s, p + "dragging", "bool")
    lst(); callreg(s, p + "clip", "GetClippingRectangle", [("slot", 10)], ret="reg"); stash(s, 40)
    for f in ("X", "Y", "Width", "Height"):
        unstash(s, 40); regf(s, f); regval(s, p + "clip." + f, "i32")

def entries(s, p, n_rec, n_filt):
    for f, n in (("_recipes", n_rec), ("_filteredRecipes", n_filt)):
        for i in range(n):
            for g in ("index", "availableIndex", "gridIndex"):
                inst(s); regf(s, f); callreg(s, "x", "get_Item", [("i32", i)], ret="reg"); regf(s, g); regval(s, "%s%s.%d.%s" % (p, f, i, g), "i32")

TICKS = [0]
def tick(s):
    """a new GameTime(total, elapsed) for this frame: the client's fixed step, 1/60 s = 166667 ticks"""
    TICKS[0] += 166667
    newobj(s, "System.TimeSpan, mscorlib", [("i32", TICKS[0])]); stash(s, 31)
    newobj(s, "System.TimeSpan, mscorlib", [("i32", 166667)]); stash(s, 32)
    newobj(s, "Microsoft.Xna.Framework.GameTime, FNA", [("slot", 31), ("slot", 32)]); stash(s, 30)
    reg2sf(s, "Terraria.Main", "gameTimeCache")

def boxed_int(s, v): callstatic_aq(s, "bi", "System.Convert, mscorlib", "ToInt32", [("str", str(v))], ret="reg")
def boxed_str(s, v): callstatic_aq(s, "bs", "System.String, mscorlib", "Copy", [("str", v)], ret="reg")

def keyboard(s, typed, held):
    """this frame's text events (Main.keyInt / keyString / keyCount, what FNA's TextInputEXT handler fills) and held
    keys (FNA Keyboard.keys, what Keyboard.GetState() reports)"""
    for k, (code, text) in enumerate(typed):
        boxed_int(s, code); stash(s, 44); sf2reg(s, "Terraria.Main", "keyInt"); arrsetslot(s, k, 44)
        boxed_str(s, text); stash(s, 44); sf2reg(s, "Terraria.Main", "keyString"); arrsetslot(s, k, 44)
    s.setf("Main", "keyCount", "i32", len(typed))
    sf2reg_aq(s, "Microsoft.Xna.Framework.Input.Keyboard, FNA", "keys"); callreg(s, "kc", "Clear", [])
    for key in held:
        sf2reg_aq(s, "Microsoft.Xna.Framework.Input.Keyboard, FNA", "keys"); callreg(s, "ka", "Add", [("i32", key)])

def frame(s, tag, vp, mouse, left=False, release=True, wheel=0, typed=(), held=()):
    W, H, u = VIEWPORTS[vp]
    tick(s)
    keyboard(s, typed, held)
    ui_zoom2(s, W, H, u, (ui_mouse(mouse[0], u), ui_mouse(mouse[1], u)))
    s.setf("Main", "mouseLeft", "bool", left); s.setf("Main", "mouseLeftRelease", "bool", release)
    s.setf("Main", "mouseRight", "bool", False); s.setf("Main", "mouseRightRelease", "bool", True)
    sets(s, PI, "ScrollWheelDeltaForUI", "i32", wheel)
    player_reg(s); regsetf(s, "mouseInterface", "bool", False)
    s.setf("Main", "craftingHide", "bool", False)
    for f in ("mouseX", "mouseY"): s.gets("%s.in.%s" % (tag, f), "Terraria.Main", f, "i32")
    for f in ("screenWidth", "screenHeight"): s.gets("%s.in.%s" % (tag, f), "Terraria.Main", f, "i32")
    s.gets("%s.in.uiScale" % tag, "Terraria.Main", "_uiScaleUsed", "f32")
    callstatic_aq(s, tag + ".update", NCU + ", TerrariaServer", "UpdateUI", [("slot", 30)])
    # Main.DrawInventory calls DrawUI with the inventory scale it saved after its 0.85 assignment (IL_0e8f -> IL_1643)
    s.setf("Main", "inventoryScale", "f32", 0.85)
    reset_spritebatch(s, 10)
    callstatic_aq(s, tag + ".draw", NCU + ", TerrariaServer", "DrawUI", [("slot", 10)])
    unstash(s, 10); sbdump(s, tag + ".sprites")
    state(s, tag + ".out.")

def set_guide(s, typ, n):
    s.setmouse(typ, n); sf2reg(s, "Terraria.Main", "mouseItem"); reg2sf(s, "Terraria.Main", "guideItem"); s.setmouse(0, 0)

def setup(name):
    s, world = build(name)
    s.callm2("setlang", "sfield", "SetLanguage", [("i32", 1)], static_type="Terraria.Localization.LanguageManager", static_field="Instance")
    # from here the code runs as on the desktop client (Main.dedServ = false): UserInterface.ResetState (SetState)
    # re-reads the mouse and the input pointers, and Lang.BuildMapAtlas (end of MapHelper.Initialize) builds the
    # map-object names that Main.GetRecipeRequirementsText lists, only when not Main.dedServ
    s.setf("Main", "dedServ", "bool", False)
    sets(s, "Terraria.FocusHelper", "IsSelectedApplication", "bool", True)     # the game window has focus
    client_assets(s)
    s.callstatic("Terraria.Map.MapHelper", "Initialize"); craftlib.bestiary_placeholder(s)
    device_spritebatch(s, 1920, 1080); tick(s)
    return s, world

def open_grid(s, vp, tag="open", reopen=False):
    W, H, u = VIEWPORTS[vp]
    s.gets(tag + ".focusRecipe", "Terraria.Main", "focusRecipe", "i32")
    s.dump_arr(tag + ".available", "Terraria.Main", "availableRecipe", "int")
    sf2reg(s, "Terraria.Main", "guideItem"); callstatic_aq(s, tag + ".guideObject", "System.Runtime.CompilerServices.RuntimeHelpers, mscorlib", "GetHashCode", [("reg", None)], ret="i32")
    s.gets(tag + ".mouseLeft", "Terraria.Main", "mouseLeft", "bool")
    scissor(s, 0, 0, W, H)
    ui_zoom2(s, W, H, u, (0, 0))
    if reopen:
        s.callm2(tag + ".toggle", "static", "ToggleInInventory", [("bool", False)], static_type=NCU)
    else:
        s.callm2("open", "static", "NPCChatText_GuideReverseCrafting", [], static_type="Terraria.Main")

def close_grid(s):
    s.callm2("close", "static", "Close", [("bool", True), ("bool", True)], static_type=NCU)
    s.setf("Main", "InGuideCraftMenu", "bool", False)

if __name__ == "__main__":
    name = sys.argv[1]
    script = json.load(open(sys.argv[2]))        # [[vp, [step, ...]], ...]  (gg_script.py)
    s, world = setup(name)
    frames = []
    events = []
    for vp, steps in script:
        set_guide(s, 0, 0)
        tag = "open%d" % len(events)
        open_grid(s, vp, tag)
        events.append(dict(kind="open", tag=tag, vp=vp, before=len(frames)))
        for st in steps:
            if st[0] == "guide":
                set_guide(s, st[1], st[2])
                tag = "set%d" % len(events)
                sf2reg(s, "Terraria.Main", "guideItem"); callstatic_aq(s, tag + ".guideObject", "System.Runtime.CompilerServices.RuntimeHelpers, mscorlib", "GetHashCode", [("reg", None)], ret="i32")
                events.append(dict(kind="guide", tag=tag, type=st[1], stack=st[2], before=len(frames)))
                continue
            if st[0] == "reopen":
                # the classic crafting view's grid toggle (CraftingUI.DrawGridToggle, CraftingGridControl 0):
                # NewCraftingUI.ToggleInInventory(false) -> Open(false, null) on the kept _instance
                tag = "reopen%d" % len(events)
                open_grid(s, vp, tag, reopen=True)
                events.append(dict(kind="reopen", tag=tag, vp=vp, before=len(frames)))
                continue
            if st[0] == "mouseitem":
                s.setmouse(st[1], st[2]); events.append(dict(kind="mouseitem", type=st[1], stack=st[2], before=len(frames))); continue
            tag = "f%d" % len(frames)
            _, mouse, left, release, wheel, kind = st[:6]
            typed, held = (st[6], st[7]) if len(st) > 6 else ([], [])
            frame(s, tag, vp, tuple(mouse), left, release, wheel, typed, held)
            frames.append(dict(tag=tag, vp=vp, mouse=mouse, left=left, release=release, wheel=wheel, kind=kind, typed=typed, held=held))
        close_grid(s)
    res, log = run_named(name, s); os.remove(world)
    flat = dict((t, v["ret"] if isinstance(v, dict) and "ret" in v else v) for t, v in res)
    json.dump(dict(viewports=VIEWPORTS, frames=frames, events=events, flat=flat), open(os.path.join(WORK, name + ".json"), "w"))
    print(len(frames), "frames,", sum(len(flat[f["tag"] + ".sprites"]) for f in frames), "sprites")
