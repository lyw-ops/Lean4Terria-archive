#!/usr/bin/env python3
"""Recipe and item data for the grid replay, read from the private host after gg_capture.py.

usage: gg_data.py NAME work/gg.json   -> work/NAME.json

For every recipe index that appears in Main.availableRecipe in any captured frame: createItem type / stack, the
required items (type, stack) up to the first air, Main.GetRecipeRequirementsText(recipe, false) (the vanilla text the
grid draws for the guide), and, for each of the 11 filter tabs of a real NewCraftingUI._filterer, AvailableFilters[k]
.FitsFilter(createItem). For every item type drawn (create items, materials, guide items): Item.color (packed),
alpha, glowMask, Main.itemAnimations[type] is null, ItemID.Sets.BossBag, Item.Name; GetAlpha / GetColor of White and of
NewCraftingUI.DisabledSlotColor (checked against the Lean transcription)."""
import sys, json
from gg_capture import *

def main():
    name, src = sys.argv[1], sys.argv[2]
    cap = json.load(open(src)); f = cap["flat"]
    recipes = set()
    for fr in cap["frames"]:
        t = fr["tag"]; n = f[t + ".out.numAvailable"]
        recipes.update(x for x in f[t + ".out.available"][:n] if not isinstance(x, list))
    recipes = sorted(recipes)
    s, world = setup(name)
    open_grid(s, "v1")
    for r in recipes:
        p = "r%d." % r
        s.recipe2reg(r); regf(s, "createItem"); regf(s, "type"); regval(s, p + "create.type", "i32")
        s.recipe2reg(r); regf(s, "createItem"); regf(s, "stack"); regval(s, p + "create.stack", "i32")
        for k in range(15):
            s.recipe2reg(r); regf(s, "requiredItem"); regidx(s, k); regf(s, "type"); regval(s, "%sreq%d.type" % (p, k), "i32")
            s.recipe2reg(r); regf(s, "requiredItem"); regidx(s, k); regf(s, "stack"); regval(s, "%sreq%d.stack" % (p, k), "i32")
        s.recipe2reg(r); stash(s, 41)
        callstatic_aq(s, p + "reqtext", "Terraria.Main, TerrariaServer", "GetRecipeRequirementsText", [("slot", 41), ("bool", False)], ret="str")
        s.recipe2reg(r); regf(s, "createItem"); stash(s, 42)
        # the tooltip lines ItemFilters.BySearch searches (a fresh filter with an unmatchable search builds them:
        # Main.MouseText_DrawItemTooltip_GetLinesInfo; the array's unused entries stay null)
        newobj(s, "Terraria.GameContent.Creative.ItemFilters+BySearch, TerrariaServer"); stash(s, 45)
        unstash(s, 45); callreg(s, "ss", "SetSearch", [("str", "\u0001\u0002")])
        unstash(s, 45); callreg(s, p + "searchfits", "FitsFilter", [("slot", 42)], ret="bool")
        for k in range(30):
            unstash(s, 45); regf(s, "_toolTipLines"); regidx(s, k)
            callstatic_aq(s, "%sline%d" % (p, k), "System.String, mscorlib", "Concat", [("reg", None), ("str", "")], ret="str")
        for k in range(11):
            inst(s); regf(s, "_filterer"); regf(s, "AvailableFilters"); callreg(s, "x", "get_Item", [("i32", k)], ret="reg")
            callreg(s, "%sfit%d" % (p, k), "FitsFilter", [("slot", 42)], ret="bool")
    res, log = run_named(name + "_r", s); os.remove(world)
    rf = dict((t, v["ret"] if isinstance(v, dict) and "ret" in v else v) for t, v in res)
    items = set()
    for r in recipes:
        items.add(rf["r%d.create.type" % r])
        for k in range(15):
            if rf["r%d.req%d.type" % (r, k)] > 0: items.add(rf["r%d.req%d.type" % (r, k)])
    items.update([9, 22, 23])
    items = sorted(items)
    s, world = setup(name)
    s.callm2("open", "static", "NPCChatText_GuideReverseCrafting", [], static_type="Terraria.Main")
    for t in items:
        p = "i%d." % t
        s.setmouse(t, 1)
        sf2reg(s, "Terraria.Main", "mouseItem"); regf(s, "color"); callreg(s, p + "color", "ToString", [], ret="str")
        sf2reg(s, "Terraria.Main", "mouseItem"); regf(s, "alpha"); regval(s, p + "alpha", "i32")
        sf2reg(s, "Terraria.Main", "mouseItem"); regf(s, "glowMask"); toint(s, p + "glowMask")
        sf2reg(s, "Terraria.Main", "mouseItem"); callreg(s, p + "name", "get_Name", [], ret="str")
        sf2reg(s, "Terraria.Main", "itemAnimations"); regidx(s, t); isnull(s, p + "noAnimation")
        for cname, cslot in (("white", None), ("disabled", "DisabledSlotColor")):
            if cslot: sf2reg(s, NCU, cslot)
            else: callstatic_aq(s, "w", "Microsoft.Xna.Framework.Color, FNA", "get_White", [], ret="reg")
            stash(s, 43)
            sf2reg(s, "Terraria.Main", "mouseItem"); callreg(s, "a", "GetAlpha", [("slot", 43)], ret="reg"); callreg(s, "%salpha.%s" % (p, cname), "ToString", [], ret="str")
            sf2reg(s, "Terraria.Main", "mouseItem"); callreg(s, "c", "GetColor", [("slot", 43)], ret="reg"); callreg(s, "%sgetcolor.%s" % (p, cname), "ToString", [], ret="str")
    s.setmouse(0, 0)
    for k, n in (("title", 25), ("guideEmpty", 24), ("guideShowing", 21)):
        sf2reg(s, "Terraria.Lang", "inter"); regidx(s, n); callreg(s, "lang." + k, "get_Value", [], ret="str")
    s.callm2("lang.searchHint", "static", "GetTextValue", [("str", "UI.PlayerNameSlot")], ret="str", static_type="Terraria.Localization.Language")
    s.dump_arr("bossbag", "Terraria.ID.ItemID+Sets", "BossBag", "bool")
    res, log = run_named(name + "_i", s); os.remove(world)
    it = dict((t, v["ret"] if isinstance(v, dict) and "ret" in v else v) for t, v in res)
    # Main.itemAnimations of the animated ones: kind, FrameCount, Frame, TicksPerFrame, PingPong
    anim = [t for t in items if it["i%d.noAnimation" % t] is False]
    s, world = setup(name)
    for t in anim:
        p = "i%d." % t
        sf2reg(s, "Terraria.Main", "itemAnimations"); regidx(s, t); regstr(s, p + "anim.kind")
        for g in ("FrameCount", "Frame", "TicksPerFrame"):
            sf2reg(s, "Terraria.Main", "itemAnimations"); regidx(s, t); regf(s, g); regval(s, p + "anim." + g, "i32")
        sf2reg(s, "Terraria.Main", "itemAnimations"); regidx(s, t); regf(s, "PingPong"); regval(s, p + "anim.PingPong", "bool")
    res, log = run_named(name + "_a", s); os.remove(world)
    it.update(dict((t, v["ret"] if isinstance(v, dict) and "ret" in v else v) for t, v in res))
    json.dump({k: it["lang." + k] for k in ("title", "guideEmpty", "guideShowing", "searchHint")},
              open(os.path.join(WORK, "gg_lang.json"), "w"))
    json.dump(dict(recipes=recipes, items=items, r=rf, i=it), open(os.path.join(WORK, name + ".json"), "w"))
    print(len(recipes), "recipes,", len(items), "items")

main()
