#!/usr/bin/env python3
"""Vanilla 1.4.5.8 reference for the production crafting-grid catalogue, read from the private host (the grid round's
probe/ host: private TerrariaServer.exe / FNA.dll / Probe.exe copies, client asset state, en-US).

usage: cp_dump.py items  FIRST LAST  -> ../work/items_FIRST_LAST.json   (item types FIRST .. LAST inclusive)
       cp_dump.py recipes FIRST LAST -> ../work/recipes_FIRST_LAST.json (Main.recipe indices)
       cp_dump.py env                -> ../work/env.json  (player / world values the tooltip lines read, sets, legend keys)

Per item type t (a fresh Main.mouseItem with SetDefaults(t), stack 1): the Item fields the grid's catalogue rules read,
Item.Name, the LocalizedText keys of Lang._itemNameCache[t] / Lang._itemTooltipCache[t]._text, Main.itemAnimations[t],
ItemID.Sets.ToolTipDamageMultiplier[t], the 11 tab verdicts of a real NewCraftingUI._filterer
(AvailableFilters[k].FitsFilter) and the tooltip lines a fresh ItemFilters.BySearch builds
(Main.MouseText_DrawItemTooltip_GetLinesInfo, the lines BySearch searches).
Per recipe: create type / stack, Main.GetRecipeRequirementsText(recipe, false) with WorldGen.crimson false and true,
the 11 verdicts and the BySearch lines of recipe.createItem itself."""
import sys, os, json
CP_HERE = os.path.dirname(os.path.abspath(__file__))
GRID_PROBE = os.path.normpath(os.path.join(CP_HERE, "..", "..", "probe"))
sys.path.insert(0, GRID_PROBE)
os.chdir(GRID_PROBE)
sys.path.insert(0, CP_HERE)
import cp_order                   # noqa: E402,F401  (Program.RunGame order: language before the Lang caches)
from gg_capture import *          # noqa: E402  (setup, open_grid, inst, isnull, toint, sf2reg, regf, ...)

OUT = os.path.normpath(os.path.join(CP_HERE, "..", "work"))   # gg_capture's star import rebinds HERE
NLINES = 30

I32 = ["type", "damage", "crit", "useAnimation", "useTime", "useStyle", "shoot", "mountType", "buffType", "buffTime",
       "fishingPole", "bait", "headSlot", "bodySlot", "legSlot", "tileWand", "defense", "pick", "axe", "hammer",
       "tileBoost", "healLife", "healMana", "mana", "createTile", "createWall", "placeStyle", "ammo", "useAmmo", "rare",
       "value", "maxStack", "alpha", "tooltipContext", "prefix", "stack", "holdStyle"]
BOOL = ["consumable", "material", "accessory", "vanity", "social", "hasVanityEffects", "melee", "ranged", "magic",
        "summon", "notAmmo", "questItem", "expert", "chlorophyteExtractinatorConsumable", "favorited", "buyOnce",
        "wornArmor", "sentry", "expertOnly", "noMelee"]
F32 = ["knockBack", "scale", "shootSpeed"]

def item_fields(s, p, nav):
    for f in I32: nav(); regf(s, f); toint(s, p + f)
    for f in BOOL: nav(); regf(s, f); regval(s, p + f, "bool")
    for f in F32: nav(); regf(s, f); regval(s, p + f, "f32")
    nav(); regf(s, "glowMask"); toint(s, p + "glowMask")
    nav(); regf(s, "color"); callreg(s, p + "color", "ToString", [], ret="str")
    nav(); callreg(s, p + "name", "get_Name", [], ret="str")
    nav(); regf(s, "BestiaryNotes"); callstatic_aq(s, p + "bestiaryNotes", "System.String, mscorlib", "Concat", [("reg", None), ("str", "")], ret="str")

def fits_and_lines(s, p, slot):
    """the 11 tab verdicts of the grid's filterer and the BySearch lines for the item in `slot`"""
    for k in range(11):
        inst(s); regf(s, "_filterer"); regf(s, "AvailableFilters"); callreg(s, "x", "get_Item", [("i32", k)], ret="reg")
        callreg(s, "%sfit%d" % (p, k), "FitsFilter", [("slot", slot)], ret="bool")
    newobj(s, "Terraria.GameContent.Creative.ItemFilters+BySearch, TerrariaServer"); stash(s, 45)
    unstash(s, 45); callreg(s, "ss", "SetSearch", [("str", "\u0001\u0002")])
    unstash(s, 45); callreg(s, p + "searchfits", "FitsFilter", [("slot", slot)], ret="bool")
    for k in range(NLINES):
        unstash(s, 45); regf(s, "_toolTipLines"); regidx(s, k); isnull(s, "%sline%d.null" % (p, k))
        unstash(s, 45); regf(s, "_toolTipLines"); regidx(s, k)
        callstatic_aq(s, "%sline%d" % (p, k), "System.String, mscorlib", "Concat", [("reg", None), ("str", "")], ret="str")

def unwrap(res):
    return dict((t, v["ret"] if isinstance(v, dict) and "ret" in v else v) for t, v in res)

def items(first, last):
    s, world = setup("cpi")
    open_grid(s, "v1")
    for t in range(first, last + 1):
        p = "i%d." % t
        s.setmouse(t, 1)
        nav = lambda: sf2reg(s, "Terraria.Main", "mouseItem")
        item_fields(s, p, nav)
        sf2reg(s, "Terraria.Lang", "_itemNameCache"); regidx(s, t); regf(s, "Key"); regstr(s, p + "nameKey")
        sf2reg(s, "Terraria.Lang", "_itemTooltipCache"); regidx(s, t); regf(s, "_text"); isnull(s, p + "tooltipNull")
        sf2reg(s, "Terraria.Lang", "_itemTooltipCache"); regidx(s, t); regf(s, "_text")
        callstatic_aq(s, p + "tooltipValue", "System.String, mscorlib", "Concat", [("reg", None), ("str", "")], ret="str")
        sf2reg(s, "Terraria.Main", "itemAnimations"); regidx(s, t); isnull(s, p + "noAnimation")
        sf2reg(s, "Terraria.ID.ItemID+Sets", "ToolTipDamageMultiplier"); regidx(s, t); regval(s, p + "tipDamageMul", "f32")
        sf2reg(s, "Terraria.Main", "mouseItem"); stash(s, 42)
        fits_and_lines(s, p, 42)
    s.setmouse(0, 0)
    res, log = run_named("cpi", s); os.remove(world)
    it = unwrap(res)
    anim = [t for t in range(first, last + 1) if it["i%d.noAnimation" % t] is False]
    if anim:
        s, world = setup("cpa")
        for t in anim:
            p = "i%d." % t
            sf2reg(s, "Terraria.Main", "itemAnimations"); regidx(s, t); regstr(s, p + "anim.kind")
            for g in ("FrameCount", "Frame", "TicksPerFrame", "FrameCounter"):
                sf2reg(s, "Terraria.Main", "itemAnimations"); regidx(s, t); regf(s, g); regval(s, p + "anim." + g, "i32")
        res, log = run_named("cpa", s); os.remove(world)
        it.update(unwrap(res))
        s, world = setup("cpb")
        for t in anim:
            p = "i%d." % t
            if it[p + "anim.kind"] != "Terraria.DataStructures.DrawAnimationVertical": continue
            for g in ("PingPong", "NotActuallyAnimating"):
                sf2reg(s, "Terraria.Main", "itemAnimations"); regidx(s, t); regf(s, g); regval(s, p + "anim." + g, "bool")
        res, log = run_named("cpb", s); os.remove(world)
        it.update(unwrap(res))
    # ArmorSetBonuses.SetsContaining[t]: the first set (GetTooltipForSinglePiece reads sets[0])
    s, world = setup("cps")
    for t in range(first, last + 1):
        sf2reg(s, "Terraria.DataStructures.ArmorSetBonuses", "SetsContaining"); regidx(s, t); isnull(s, "i%d.sets.null" % t)
    res, log = run_named("cps", s); os.remove(world)
    it.update(unwrap(res))
    has = [t for t in range(first, last + 1) if it["i%d.sets.null" % t] is False]
    s, world = setup("cps")
    for t in has:
        p = "i%d.sets." % t
        sf2reg(s, "Terraria.DataStructures.ArmorSetBonuses", "SetsContaining"); regidx(s, t); callreg(s, p + "n", "get_Length", [], ret="i32")
    res, log = run_named("cps", s); os.remove(world)
    it.update(unwrap(res))
    has = [t for t in has if it["i%d.sets.n" % t] > 0]
    if has:
        s, world = setup("cps")
        for t in has:
            p = "i%d.sets.0." % t
            nav = lambda: (sf2reg(s, "Terraria.DataStructures.ArmorSetBonuses", "SetsContaining"), regidx(s, t), regidx(s, 0))
            nav(); regf(s, "Description"); regf(s, "Key"); regstr(s, p + "descKey")
            nav(); regf(s, "PrimaryPart"); toint(s, p + "primary")
            for g in ("Head", "Body", "Legs"): nav(); regf(s, g); toint(s, p + g)
        res, log = run_named("cps", s); os.remove(world)
        it.update(unwrap(res))
    json.dump(it, open(os.path.join(OUT, "items_%d_%d.json" % (first, last)), "w"))
    print(last - first + 1, "items", len(anim), "animated")

def recipes(first, last):
    s, world = setup("cpr")
    open_grid(s, "v1")
    for r in range(first, last + 1):
        p = "r%d." % r
        s.recipe2reg(r); regf(s, "createItem"); regf(s, "type"); regval(s, p + "create.type", "i32")
        s.recipe2reg(r); regf(s, "createItem"); regf(s, "stack"); regval(s, p + "create.stack", "i32")
        s.recipe2reg(r); regf(s, "createItem"); regf(s, "tooltipContext"); regval(s, p + "create.tooltipContext", "i32")
        s.recipe2reg(r); regf(s, "createItem"); regf(s, "prefix"); toint(s, p + "create.prefix")
        s.recipe2reg(r); stash(s, 41)
        for crimson in (False, True):
            sets(s, "Terraria.WorldGen", "crimson", "bool", crimson)
            callstatic_aq(s, p + "reqtext.%d" % crimson, "Terraria.Main, TerrariaServer", "GetRecipeRequirementsText",
                          [("slot", 41), ("bool", False)], ret="str")
        sets(s, "Terraria.WorldGen", "crimson", "bool", False)
        s.recipe2reg(r); regf(s, "createItem"); stash(s, 42)
        fits_and_lines(s, p, 42)
    res, log = run_named("cpr", s); os.remove(world)
    json.dump(unwrap(res), open(os.path.join(OUT, "recipes_%d_%d.json" % (first, last)), "w"))
    print(last - first + 1, "recipes")

PLAYER_F32 = ["meleeDamage", "rangedDamage", "magicDamage", "minionDamage", "minionKB", "stealth", "manaCost",
              "rapidAttackBonus", "arrowDamage", "bulletDamage"]
PLAYER_I32 = ["meleeCrit", "rangedCrit", "magicCrit", "revolverCritChanceBonus", "chest", "difficulty"]
PLAYER_BOOL = ["magicQuiver", "spaceGun", "downedDD2EventAnyDifficulty"]

def env():
    s, world = setup("cpe")
    open_grid(s, "v1")
    for f in PLAYER_F32: player_reg(s); regf(s, f); regval(s, "p." + f, "f32")
    for f in PLAYER_I32: player_reg(s); regf(s, f); toint(s, "p." + f)
    for f in PLAYER_BOOL: player_reg(s); regf(s, f); regval(s, "p." + f, "bool")
    for g in ("get_bowEffectiveDamage", "get_gunEffectiveDamage", "get_specialistEffectiveDamage"):
        player_reg(s); callreg(s, "p." + g, g, [], ret="f32")
    player_reg(s); callreg(s, "p.selectedItemIndex", "get_selectedItem", [], ret="i32")
    for k in range(10):
        player_reg(s); regf(s, "inventory"); regidx(s, k); regf(s, "type"); regval(s, "p.inv%d.type" % k, "i32")
        player_reg(s); regf(s, "inventory"); regidx(s, k); regf(s, "crit"); regval(s, "p.inv%d.crit" % k, "i32")
    player_reg(s); callreg(s, "p.has905", "HasItem", [("i32", 905)], ret="bool")
    for t, f, k in (("Terraria.NPC", "downedPlantBoss", "bool"), ("Terraria.Main", "tenthAnniversaryWorld", "bool"),
                    ("Terraria.Main", "getGoodWorld", "bool"), ("Terraria.Main", "remixWorld", "bool"),
                    ("Terraria.WorldGen", "crimson", "bool"), ("Terraria.Main", "myPlayer", "i32"),
                    ("Terraria.ID.ItemID", "Count", "i32")):
        if k == "bool": sf2reg(s, t, f); regval(s, "w." + f, "bool")
        else: sf2reg(s, t, f); toint(s, "w." + f)
    s.callm2("w.expertMode", "static", "get_expertMode", [], ret="bool", static_type="Terraria.Main")
    s.callm2("w.npcShop", "static", "get_npcShop", [], ret="i32", static_type="Terraria.Main")
    s.callm2("w.mechdusa", "static", "get_Mechdusa", [], ret="bool", static_type="Terraria.GameContent.SpecialSeedFeatures")
    for t, f in (("Terraria.Main", "projHook"), ("Terraria.Main", "lightPet"), ("Terraria.Main", "vanityPet"),
                 ("Terraria.Main", "tileFrameImportant"), ("Terraria.ID.ProjectileID+Sets", "IsAWhip"),
                 ("Terraria.ID.BuffID+Sets", "IsWellFed"), ("Terraria.ID.MountID+Sets", "Cart"),
                 ("Terraria.ID.ItemID+Sets", "PlaceTileOnAltUse"), ("Terraria.ID.ItemID+Sets", "IsWireableStatue"),
                 ("Terraria.ID.ItemID+Sets", "UsesCursedByPlanteraTooltip"), ("Terraria.ID.ItemID+Sets", "RapidAttackBonusDamage"),
                 ("Terraria.ID.ItemID+Sets", "BossBag"), ("Terraria.ID.ItemID+Sets", "IsRangedSpecialistWeapon"),
                 ("Terraria.ID.AmmoID+Sets", "IsArrow"), ("Terraria.ID.AmmoID+Sets", "IsBullet"),
                 ("Terraria.ID.AmmoID+Sets", "IsSpecialist"), ("Terraria.ID.TileID+Sets+Wiring", "IsATrigger"),
                 ("Terraria.ID.TileID+Sets+Wiring", "IsAMechanism"), ("Terraria.UI.ItemSlot", "canLoadoutShareAt")):
        s.dump_arr("set." + t + "." + f, t, f, "bool")
    s.dump_arr("set.ItemID.Sets.IsAMaterial", "Terraria.ID.ItemID+Sets", "IsAMaterial", "bool")
    s.dump_arr("map.ItemID.Sets.TextureCopyLoad", "Terraria.ID.ItemID+Sets", "TextureCopyLoad", "int")
    for f in ("ItemIconPulse", "TrapSigned", "DrawUnsafeIndicator"):
        s.dump_arr("set.Terraria.ID.ItemID+Sets." + f, "Terraria.ID.ItemID+Sets", f, "bool")
    for f in ("Arrow", "Stake"): sf2reg(s, "Terraria.ID.AmmoID", f); toint(s, "p.ammo" + f)
    # ArmorSetBonuses.SetsContaining: per item type with a set, the single-piece tooltip (GetTooltipForSinglePiece)
    res, log = run_named("cpe", s); os.remove(world)
    json.dump(unwrap(res), open(os.path.join(OUT, "env.json"), "w"))
    print("env")

def tipkeys():
    """Lang._itemTooltipCache[t]._text.Key for every type whose tooltip text is not null (items_*.json: tooltipNull)"""
    import glob
    it = {}
    for f in glob.glob(os.path.join(OUT, "items_*.json")): it.update(json.load(open(f)))
    ts = sorted(int(k[1:].split(".")[0]) for k, v in it.items() if k.endswith(".tooltipNull") and v is False)
    s, world = setup("cpk")
    for t in ts:
        sf2reg(s, "Terraria.Lang", "_itemTooltipCache"); regidx(s, t); regf(s, "_text"); regf(s, "Key"); regstr(s, "i%d.tooltipKey" % t)
    res, log = run_named("cpk", s); os.remove(world)
    out = dict((k, v) for k, v in unwrap(res).items() if k.endswith(".tooltipKey"))
    json.dump(out, open(os.path.join(OUT, "tipkeys.json"), "w"))
    print(len(out), "tooltip keys")

def anim(ticks=240):
    """Main.DoUpdate_AnimateItemIcons run `ticks` times; Frame of every registered DrawAnimationVertical after each"""
    s, world = setup("cpn")
    sf2reg(s, "Terraria.Main", "itemAnimationsRegistered"); callreg(s, "n", "get_Count", [], ret="i32")
    res, log = run_named("cpn", s); os.remove(world)
    n = unwrap(res)["n"]
    s, world = setup("cpn")
    for k in range(n):
        sf2reg(s, "Terraria.Main", "itemAnimationsRegistered"); callreg(s, "reg%d" % k, "get_Item", [("i32", k)], ret="i32")
    res, log = run_named("cpn", s); os.remove(world)
    regs = [unwrap(res)["reg%d" % k] for k in range(n)]
    s, world = setup("cpn")
    for tick in range(ticks + 1):
        if tick: s.callm2("tick%d" % tick, "static", "DoUpdate_AnimateItemIcons", [], static_type="Terraria.Main")
        for t in regs:
            sf2reg(s, "Terraria.Main", "itemAnimations"); regidx(s, t); isnull(s, "a%d.%d.null" % (tick, t))
    res, log = run_named("cpn", s); os.remove(world)
    nulls = unwrap(res)
    live = [t for t in regs if nulls["a0.%d.null" % t] is False]
    s, world = setup("cpn")
    for tick in range(ticks + 1):
        if tick: s.callm2("tick%d" % tick, "static", "DoUpdate_AnimateItemIcons", [], static_type="Terraria.Main")
        for t in live:
            sf2reg(s, "Terraria.Main", "itemAnimations"); regidx(s, t); regf(s, "Frame"); regval(s, "a%d.%d" % (tick, t), "i32")
    res, log = run_named("cpn", s); os.remove(world)
    out = unwrap(res); out["registered"] = regs; out["live"] = live; out["ticks"] = ticks
    json.dump(out, open(os.path.join(OUT, "anim.json"), "w"))
    print(len(regs), "registered,", len(live), "live,", ticks, "ticks")

def texalias():
    """TextureAssets.Item[t].Value.Tag (the content path the client asset state carries) after the real
    AssetInitializer.LoadTextures, for every t with ItemID.Sets.TextureCopyLoad[t] != -1 and for their sources"""
    env = json.load(open(os.path.join(OUT, "env.json")))
    m = [x for x in env["map.ItemID.Sets.TextureCopyLoad"] if not isinstance(x, list)]
    ts = sorted(set([t for t, v in enumerate(m) if v != -1] + [v for v in m if v != -1]))
    s, world = setup("cpx")
    for t in ts:
        sf2reg(s, "Terraria.GameContent.TextureAssets", "Item"); regidx(s, t); callreg(s, "v", "get_Value", [], ret="reg")
        callreg(s, "tag", "get_Tag", [], ret="reg"); regstr(s, "tex%d" % t)
    res, log = run_named("cpx", s); os.remove(world)
    out = dict((k, v) for k, v in unwrap(res).items() if k.startswith("tex"))
    json.dump(out, open(os.path.join(OUT, "texalias.json"), "w"))
    print(len(out), "texture slots")

def tiles():
    """the map-legend LocalizedText key Main.GetRecipeRequirementsText shows for each required tile (and style 1 of 26)"""
    import re
    data = open(os.path.join(CP_HERE, "..", "..", "..", "..", "..", "Lean4Terria", "OriginalRecipeCatalog", "Data.lean")).read()
    req = sorted(set(int(m.split()[4]) for m in re.findall(r"R \d+ \d+ \d+ -?\d+", data) if int(m.split()[4]) >= 0))
    pairs = [(t, 0) for t in req] + [(26, 1)]
    s, world = setup("cpt")
    for t, st in pairs:
        s.callm2("t%d.%d.lookup" % (t, st), "static", "TileToLookup", [("i32", t), ("i32", st)], ret="i32", static_type="Terraria.Map.MapHelper")
    res, log = run_named("cpt", s); os.remove(world)
    out = unwrap(res)
    s, world = setup("cpt")
    for t, st in pairs:
        sf2reg(s, "Terraria.Lang", "_mapLegendCache"); regidx(s, out["t%d.%d.lookup" % (t, st)]); regf(s, "Key"); regstr(s, "t%d.%d.key" % (t, st))
        sf2reg(s, "Terraria.Lang", "_mapLegendCache"); regidx(s, out["t%d.%d.lookup" % (t, st)]); callreg(s, "t%d.%d.value" % (t, st), "get_Value", [], ret="str")
    res, log = run_named("cpt", s); os.remove(world)
    out.update(unwrap(res)); out["pairs"] = pairs
    json.dump(out, open(os.path.join(OUT, "tiles.json"), "w"))
    print(len(pairs), "tiles")

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    kind = sys.argv[1]
    if kind == "items": items(int(sys.argv[2]), int(sys.argv[3]))
    elif kind == "recipes": recipes(int(sys.argv[2]), int(sys.argv[3]))
    elif kind == "env": env()
    elif kind == "tiles": tiles()
    elif kind == "tipkeys": tipkeys()
    elif kind == "anim": anim()
    elif kind == "texalias": texalias()
