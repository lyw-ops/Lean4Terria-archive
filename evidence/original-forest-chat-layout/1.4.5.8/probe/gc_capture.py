#!/usr/bin/env python3
"""Guide Crafting button and guide material slot, vanilla 1.4.5.8, through the private Mono host.

usage: gc_capture.py NAME      -> work/NAME.json

Fixture: the guide-dialogue fixture (complete seed-42 small world, Guide in slot 1 with the desktop 40 x 56 draw frame,
player 1, en-US), plus Terraria.Map.MapHelper.Initialize (client start-up; recipe station names).

The host is the dedicated-server build, which cannot construct NewCraftingUI (UIPanel asks Main.Assets for textures).
The capture therefore runs with Player.Settings.CraftingGridControl = 1 (the Classic list) so that
Main.NPCChatText_GuideReverseCrafting runs to the end; every Main / Recipe / ItemSlot / Player method below is the real
one. Pass 1 reads Item.material of every item type; pass 2 runs a script of steps (SCRIPT), each followed by a full
snapshot (snap): guide item, cursor item, the 59 inventory slots, the Main crafting / menu fields, the dialogue fields,
Main.availableRecipe, and the world items when asked.

Step kinds (the Lean replay interprets the same list):
  button                 Main.NPCChatText_GuideReverseCrafting()            (GuideReverseCrafting.Interact)
  guide L LR R RR SH     ItemSlot.Handle(ref Main.guideItem, 7, true)        (the guide slot, mouse over it)
  inv K L LR R RR SH     ItemSlot.Handle(player.inventory, 0, K, true)       (an inventory slot, mouse over it)
  recipes                Recipe.UpdateRecipeList()                          (DrawInventory / NewCraftingUI.UpdateContents)
  hover I L LR R RR      Main.HoverOverCraftingItemButton(I)                 (the Classic recipe button I)
  scroll D               PlayerInput.ScrollWheelDelta = D; Main.DoScrollingInInventory()
  update KEYS            Player.Update(1) in the "UpdatePlayers" stream with PlayerInput keys KEYS ("-" none)
  draw                   Main.DoDraw's stackSplit-- (host op DECSPLIT), then Main.DrawInterface_26_InterfaceLogic3()
  drawinv                the guide-exit block of Main.DrawInventory (IL_1d7a..IL_1dd5), which the host cannot draw:
                         InGuideCraftMenu = false; NewCraftingUI.Close(true, true); player.dropItemCheck()  (real calls)
  setguide T N           Main.guideItem = new Item(T) x N          (test input)
  setmouse T N           Main.mouseItem = new Item(T) x N          (test input)
  setinv K T N           player.inventory[K] = new Item(T) x N     (test input)
  fav K                  player.inventory[K].favorited = true      (test input)
  setfocus F             Main.focusRecipe = F                      (test input)
  place X Y              player position (test input)
  clearitems             Main.item cleared (host op CLEARITEMS; test input)
  items                  (snapshot of Main.item as well)
The test-input kinds take no snapshot; Main.availableRecipe is read after `recipes` only (nothing else writes it)."""
import sys
from gclib import *

ITEM_COUNT = 6196            # ItemID.Count (read back and checked in pass 1)
WOOD, GEL, SWORD, IRONBAR, TORCH, LENS = 9, 23, 3507, 22, 8, 38
NONMAT = 3509                # Copper Pickaxe: Item.material false (the Copper Shortsword 3507 is a material)

INPUT_KINDS = ("setguide", "setmouse", "setinv", "fav", "setfocus", "place", "clearitems")

def snap(s, tag, items=False, avail=True):
    guide_item(s, tag + ".guide"); mouse_item(s, tag + ".mouse")
    s.dumpinv(tag + ".inv")
    for k in (10, 11, 12, 13, 14):
        inv_item(s, "%s.slot%d" % (tag, k), k)
    menu_state(s, tag)
    if avail: s.dump_arr(tag + ".avail", MAIN, "availableRecipe", "int")
    player_reg(s); regf(s, "position"); regval(s, tag + ".pos", "vec2")
    if items: s.items(tag + ".items")

def flags(a):
    return dict(left=a[0] == "1", left_release=a[1] == "1", right=a[2] == "1", right_release=a[3] == "1",
                shift=len(a) > 4 and a[4] == "1")

def run_step(s, k, step, ctx):
    kind, args = step[0], step[1:]
    tag = "s%d" % k
    if kind == "button":
        s.callm2(tag + ".call", "static", "NPCChatText_GuideReverseCrafting", [], static_type=MAIN)
    elif kind == "guide":
        mouse(s, **flags(args)); handle_guide_slot(s, tag + ".call"); mouse(s)
    elif kind == "inv":
        mouse(s, **flags(args[1:])); handle_inventory_slot(s, tag + ".call", int(args[0])); mouse(s)
    elif kind == "recipes":
        s.callstatic("Terraria.Recipe", "UpdateRecipeList")
    elif kind == "hover":
        mouse(s, **flags(args[1:] + ["0"]))
        s.callm2(tag + ".call", "static", "HoverOverCraftingItemButton", [("i32", int(args[0]))], static_type=MAIN); mouse(s)
    elif kind == "scroll":
        sets(s, "Terraria.GameInput.PlayerInput", "ScrollWheelDelta", "i32", int(args[0]))
        s.callm2(tag + ".call", "static", "DoScrollingInInventory", [], static_type=MAIN)
        sets(s, "Terraria.GameInput.PlayerInput", "ScrollWheelDelta", "i32", 0)
    elif kind == "update":
        s.keys([] if args[0] == "-" else args[0].split("+")); s.swap("UpdatePlayers"); s.calli("Update", WHO); s.keys([])
    elif kind == "draw":
        s.b += bytes([74])                                                  # DECSPLIT
        s.callm2(tag + ".call", "static", "DrawInterface_26_InterfaceLogic3", [], static_type=MAIN)
    elif kind == "drawinv":
        s.setf("Main", "InGuideCraftMenu", "bool", False)
        s.callm2(tag + ".close", "static", "Close", [("bool", True), ("bool", True)], static_type="Terraria.GameContent.UI.NewCraftingUI")
        s.callm2(tag + ".drop", "player", "dropItemCheck", [])
    elif kind == "setguide":
        s.setmouse(int(args[0]), int(args[1])); sf2reg(s, MAIN, "mouseItem"); reg2sf(s, MAIN, "guideItem"); s.setmouse(0, 0)
    elif kind == "setmouse":
        s.setmouse(int(args[0]), int(args[1]))
    elif kind == "setinv":
        s.setinv(int(args[0]), int(args[1]), int(args[2]))
    elif kind == "fav":
        player_reg(s); regf(s, "inventory"); regidx(s, int(args[0])); regsetf(s, "favorited", "bool", True)
    elif kind == "setfocus":
        s.setf("Main", "focusRecipe", "i32", int(args[0]))
    elif kind == "place":
        place_player(s, float(args[0]), float(args[1]))
    elif kind == "items":
        pass
    elif kind == "clearitems":
        s.clear_items()
    else:
        raise ValueError(step)
    if kind not in INPUT_KINDS:
        snap(s, tag, items=(kind in ("drawinv", "update", "items")), avail=(kind == "recipes"))

def script(ppx, ppy, materials):
    S = []
    add = lambda *a: S.append([str(x) for x in a])
    # the starting inventory (slots 0-2 hold the spawn sword, pickaxe and axe)
    for k, t, n in ((10, WOOD, 50), (11, NONMAT, 1), (12, GEL, 30), (13, IRONBAR, 5), (14, TORCH, 10)):
        add("setinv", k, t, n)
    add("recipes")                                  # the inventory list before the menu (no guide item)
    add("button")                                   # Crafting
    add("recipes")
    # --- the guide material slot, left button
    add("guide", 1, 1, 0, 1, 0)                     # empty cursor, empty slot: nothing
    add("setmouse", WOOD, 20); add("guide", 1, 1, 0, 1, 0); add("recipes")          # put wood x 20
    add("guide", 1, 0, 0, 1, 0)                     # button held (no release): nothing
    add("guide", 1, 1, 0, 1, 0); add("recipes")     # take it back (cursor wood x 20, slot empty -> inventory list)
    add("guide", 1, 1, 0, 1, 0)                     # put it again
    add("setmouse", GEL, 30); add("guide", 1, 1, 0, 1, 0); add("recipes")           # swap: slot gel, cursor wood
    add("setmouse", GEL, 9990); add("guide", 1, 1, 0, 1, 0)                         # merge up to 9999, 21 stay on the cursor
    add("setmouse", NONMAT, 1); add("guide", 1, 1, 0, 1, 0)                          # not a material: refused
    add("setmouse", 0, 0)
    # --- right button: one item into the cursor, then the stack-split cooldown
    add("guide", 0, 1, 1, 1, 0)
    add("guide", 0, 1, 1, 0, 0)                     # still held, cooldown: nothing
    add("draw"); add("draw"); add("guide", 0, 1, 1, 0, 0)
    add("guide", 1, 1, 0, 1, 0)                     # left click: the single gel goes back onto the stack
    add("setmouse", NONMAT, 1); add("guide", 0, 1, 1, 1, 0); add("setmouse", 0, 0)  # right click with a non-stacking cursor
    # --- Shift-click: inventory -> guide slot swaps whole stacks (materials only, not favorited)
    add("inv", 10, 1, 1, 0, 1, 1); add("recipes")   # wood x 50 <-> gel x 9999
    add("inv", 11, 1, 1, 0, 1, 1)                   # the pickaxe is no material: an ordinary click picks it up
    add("inv", 11, 1, 1, 0, 1, 0)                   # put it back
    add("fav", 13); add("inv", 13, 1, 1, 0, 1, 1)   # favorited iron bar: ordinary click
    add("inv", 13, 1, 1, 0, 1, 0)
    add("inv", 14, 1, 1, 0, 1, 1); add("recipes")   # torch x 10 <-> wood x 50
    # --- Shift-click on the guide slot: back into the inventory (GetItem)
    add("guide", 1, 1, 0, 1, 1); add("recipes")
    add("guide", 1, 1, 0, 1, 1)                     # empty: nothing
    # --- recipe focus: click, scroll, refocus
    add("setguide", WOOD, 1); add("recipes")
    add("hover", 5, 1, 1, 0, 1)                     # click recipe 5 (not focused): focus 5, stackSplit 15
    add("hover", 5, 0, 1, 0, 1)                     # released: the click lock clears
    add("hover", 5, 1, 1, 0, 1)                     # click the focused recipe: no craft while a guide item is set
    add("hover", 9, 0, 1, 1, 1)                     # right click focuses too
    add("hover", 9, 0, 1, 0, 1)
    for d in (120, 360, -240, 120 * 500, -120 * 1000, 120 * 17, 0, 60):
        add("scroll", d)
    for f, other in ((17, GEL), (40, TORCH), (3, LENS), (134, GEL), (60, IRONBAR)):
        add("setguide", WOOD, 1); add("recipes"); add("setfocus", f); add("recipes")
        add("setguide", other, 1); add("recipes")
    add("setguide", 0, 0); add("recipes")           # slot emptied: back to the inventory list, refocused
    # --- every material, chained (the focus each time an arbitrary value; refocus from the previous list)
    for i, t in enumerate(materials):
        add("setfocus", (t * 37) % 151); add("setguide", t, 1 + (t % 5)); add("recipes")
    add("setguide", 0, 0); add("recipes")
    # --- exit 1: the inventory key while talking (ToggleInv closes the chat and the inventory), then the draw clears
    #     InGuideCraftMenu, then the next update's dropItemCheck returns the material
    add("setguide", WOOD, 20); add("recipes")
    add("update", "-"); add("draw")
    add("update", "Inventory"); add("draw")
    add("update", "-"); add("draw")
    add("update", "-")
    return S

def script2(ppx, ppy):
    """second talk: exit 2 (inventory full: the material overflows into the world) and exit 3 (walking away)"""
    S = []
    add = lambda *a: S.append([str(x) for x in a])
    add("button"); add("setguide", GEL, 7); add("recipes")
    for k in range(50): add("setinv", k, SWORD, 1)
    add("guide", 1, 1, 0, 1, 1)                     # Shift-click with no room: ItemSpace says no -> ordinary click
    add("guide", 1, 1, 0, 1, 0)                     # put it back
    add("update", "-"); add("draw")
    add("update", "Inventory"); add("draw")
    add("update", "-"); add("items")
    return S

def script3(ppx, ppy):
    S = []
    add = lambda *a: S.append([str(x) for x in a])
    add("clearitems")                               # part b's overflow item would be picked up by Player.Update here
    for k in range(50): add("setinv", k, 0, 0)
    add("setinv", 10, WOOD, 50)
    add("button"); add("setguide", IRONBAR, 3); add("recipes")
    add("update", "-"); add("draw")
    add("place", ppx - 300, ppy); add("update", "-"); add("draw")      # out of reach: Player.Update closes the talk
    add("update", "-"); add("draw")                                   # DrawInventory not run on the host: still held
    add("drawinv")                                                    # its guide-exit block
    add("update", "-"); add("draw")
    return S

def build_pass1(name):
    s, world = build(name + "_pre")
    sf2reg(s, "Terraria.ID.ItemID", "Count"); regstr(s, "itemcount")
    for f in ("retainFavoriteOnMoveAt", "canItemSwapAt", "canFavoriteAt"):
        s.dump_arr("arr:" + f, SLOTS, f, "bool")
    s.dump_arr("arr:HasItemSwap", "Terraria.ID.ItemID+Sets", "HasItemSwap", "bool")
    s.gets("maxRecipes", "Terraria.Recipe", "maxRecipes", "i32")
    for t in range(1, ITEM_COUNT):
        s.setmouse(t, 1); sf2reg(s, MAIN, "mouseItem"); regf(s, "material"); regval(s, "mat.%d" % t, "bool")
    s.setmouse(0, 0)
    return s, world

def true_indices(dump):
    """a DUMPARR bool[] decodes as [true indices ..., ['len', n]]"""
    return [x for x in dump if not isinstance(x, (list, tuple))]

def collect_res(res):
    out = {}
    for t, v in res:
        if isinstance(v, dict) and "ret" in v: v = v["ret"]
        out[t] = v
    return out

if __name__ == "__main__":
    name = sys.argv[1]
    s, world = build_pass1(name)
    res, _ = run_named(name + "_pre", s); os.remove(world)
    pre = collect_res(res)
    assert int(pre["itemcount"]) == ITEM_COUNT, pre["itemcount"]
    materials = [t for t in range(1, ITEM_COUNT) if pre["mat.%d" % t]]
    print("item types", ITEM_COUNT - 1, "materials", len(materials))
    ppx, ppy = 33591.0, 4854.0                      # the guide-dialogue in-reach stand (Guide at 33631, 4856)
    mx, my = 33640, 4868                            # the Guide's draw-frame centre
    s, world = build(name)
    s.callstatic("Terraria.Map.MapHelper", "Initialize")
    s.callstatic("Terraria.Lighting", "Initialize")          # client start-up: the light engine (held torch light in ItemCheck)
    sets(s, "Terraria.Player+Settings", "CraftingGridControl", "i32", 1)
    s.keys([])
    steps = []
    parts = [("a", script(ppx, ppy, materials), 4242), ("b", script2(ppx, ppy), 4343), ("c", script3(ppx, ppy), 4444)]
    k = 0
    for part, S, seed in parts:
        place_player(s, ppx, ppy)
        # Player.mouseInterface is a per-frame flag (the recipe buttons set it); a fresh frame starts it false, and
        # HoverOverNPCs refuses a talk while it is set
        player_reg(s); regsetf(s, "mouseInterface", "bool", False)
        hover(s, "talk" + part, ppx, ppy, mx, my, seed)        # GuideDialogue: right-click opens the chat
        snap(s, "talk" + part)
        for st in S:
            run_step(s, k, st, None); steps.append((part, st)); k += 1
    res, _ = run_named(name, s); os.remove(world)
    flat = collect_res(res)
    json.dump(dict(materials=[pre["mat.%d" % t] for t in range(1, ITEM_COUNT)], steps=steps, stand=[ppx, ppy],
                   slotflags={f: true_indices(pre["arr:" + f]) for f in ("retainFavoriteOnMoveAt", "canItemSwapAt", "canFavoriteAt")},
                   hasItemSwap=true_indices(pre["arr:HasItemSwap"]), maxRecipes=pre["maxRecipes"],
                   mouse=[mx, my], flat=flat), open(os.path.join(WORK, name + ".json"), "w"))
    print(len(steps), "steps")
