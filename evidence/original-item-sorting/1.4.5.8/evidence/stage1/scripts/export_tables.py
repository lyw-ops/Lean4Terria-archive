#!/usr/bin/env python3
"""Export the vanilla 1.4.5.8 ItemSorting tables (read through the running game):
  * ItemSorting._layerWhiteLists: the 52 whitelists (List<int> of item types), in SetupWhiteLists order
  * ItemSorting.GetSortingLayerIndex(type) for every type 0 .. ItemID.Count-1
  * ContentSamples.ItemsByType[type] fields read by the layer filters and comparators, Item.Name (English),
    Item.CanHavePrefixes()
  * ItemID.Sets / BuffID.Sets arrays read by the comparators
-> ../data/sort_tables.json"""
import json, sys
from sortlib import *
LAYERS = ["Weapons - Melee", "Weapons - Ranged", "Weapons - Magic", "Weapons - Minions", "Weapons - Assorted", "Weapons - Ammo",
          "Tools - Picksaws", "Tools - Hamaxes", "Tools - Pickaxes", "Tools - Axes", "Tools - Hammers", "Tools - Terraforming",
          "Tools - Fishing", "Tools - Golf", "Tools - Instruments", "Tools - Keys", "Tools - Kites", "Weapons - Ammo Leftovers",
          "Tools - Misc", "Armor - Combat", "Armor - Vanity", "Armor - Accessories", "Equip - Grapple", "Equip - Mount",
          "Equip - Cart", "Equip - Light Pet", "Equip - Vanity Pet", "Potions - Dyes", "Potions - Hair Dyes", "Potions - Life",
          "Potions - Just The Mushroom", "Potions - Mana", "Potions - Elixirs", "Potions - Buffs", "Potions - Food",
          "Misc - Importants", "Misc - Painting", "Misc - Wiring", "Misc - Materials", "Misc - Just The Glowing Mushroom",
          "Misc - Ropes", "Misc - Herbs And Seeds", "Misc - Acorns", "Misc - Gems", "Misc - Boss Bags", "Misc - Critters",
          "Misc - Extractinator", "Last - Materials", "Last - Tiles (Frame Important)", "Last - Tiles (Common), Walls",
          "Last - Not Trash", "Last - Trash"]
FIELDS = ["rare", "damage", "defense", "pick", "axe", "hammer", "fishingPole", "bait", "questItem", "healLife", "healMana",
          "buffType", "dye", "hairDye", "paint", "paintCoating", "vanity", "makeNPC", "value", "maxStack",
          "consumable", "ammo", "melee", "ranged", "magic", "summon", "accessory", "createTile", "createWall",
          "headSlot", "bodySlot", "legSlot", "mountType", "shoot", "mech"]
INT_SETS = ["SortingPriorityWeaponsRanged", "SortingPriorityTerraforming", "SortingPriorityToolsFishing", "SortingPriorityToolsGolf",
            "SortingPriorityToolsInstruments", "SortingPriorityToolsKeys", "SortingPriorityToolsKites", "SortingPriorityToolsMisc",
            "SortingPriorityPotionsBuffs", "SortingPriorityPotionsDyeMaterial", "SortingPriorityMiscImportants", "SortingPriorityWiring",
            "SortingPriorityMaterials", "SortingPriorityExtractibles", "SortingPriorityPainting", "SortingPriorityRopes",
            "SortingPriorityMiscHerbsAndSeeds", "SortingPriorityMiscGems", "SortingPriorityMiscAcorns", "SortingPriorityMiscBossBags"]
BOOL_SETS = ["IsFishingCrate", "IsBasicFish", "IsFood"]
COUNT = 6196
WL_COUNTS = json.load(open(os.path.join(HERE, "..", "data", "whitelist_counts.json")))   # from a first pass
lo, hi = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (0, COUNT)
s = base()
s.gets("lang", "Terraria.Localization.Language", "ActiveCulture", "i32") if False else None
sf2reg(s, "Terraria.ID.ItemID", "Count"); s.callm2("ItemID.Count", "reg", "ToString", [], ret="str")
sf2reg(s, "Terraria.ID.BuffID", "Count"); s.callm2("BuffID.Count", "reg", "ToString", [], ret="str")
sf2reg(s, "Terraria.UI.ItemSorting", "_layerCount"); s.callm2("layerCount", "reg", "ToString", [], ret="str")
if lo == 0:
    for name in LAYERS:
        sf2reg(s, "Terraria.UI.ItemSorting", "_layerWhiteLists"); s.callm2("_", "reg", "get_Item", [("str", name)], ret="reg")
        s.callm2("wl.%s.count" % name, "reg", "get_Count", [], ret="i32")
        for k in range(WL_COUNTS.get(name, 0)):
            sf2reg(s, "Terraria.UI.ItemSorting", "_layerWhiteLists"); s.callm2("_", "reg", "get_Item", [("str", name)], ret="reg")
            s.callm2("wle.%s.%d" % (name, k), "reg", "get_Item", [("i32", k)], ret="i32")
    for f in INT_SETS: s.dump_arr("set." + f, "Terraria.ID.ItemID+Sets", f, "int")
    for f in BOOL_SETS: s.dump_arr("set." + f, "Terraria.ID.ItemID+Sets", f, "bool")
    s.dump_arr("set.SortingPriorityFoodBuffs", "Terraria.ID.BuffID+Sets", "SortingPriorityFoodBuffs", "int")
for t in range(lo, hi):
    s.callm2("idx.%d" % t, "static", "GetSortingLayerIndex", [("i32", t)], ret="i32", static_type="Terraria.UI.ItemSorting")
    def item():
        sf2reg(s, "Terraria.ID.ContentSamples", "ItemsByType"); s.callm2("_", "reg", "get_Item", [("i32", t)], ret="reg")
    for f in FIELDS:
        item(); regf(s, f); s.callm2("f.%d.%s" % (t, f), "reg", "ToString", [], ret="str")
    item(); s.callm2("f.%d.Name" % t, "reg", "get_Name", [], ret="str")
    item(); s.callm2("f.%d.CanHavePrefixes" % t, "reg", "CanHavePrefixes", [], ret="bool")
res, log = run("export_%d_%d" % (lo, hi), s)
out = {"items": {}, "whitelist_counts": {}, "sets": {}}
for tag, v in res:
    if tag in ("ItemID.Count", "BuffID.Count", "layerCount"): out[tag] = int(v["ret"])
    elif tag.startswith("wl."): out["whitelist_counts"][tag[3:-6]] = v["ret"]
    elif tag.startswith("wle."): out.setdefault("whitelists", {}).setdefault(tag[4:].rsplit(".", 1)[0], []).append(v["ret"])
    elif tag.startswith("set."):
        n = v[-1][1]; out["sets"][tag[4:]] = ([1 if i in set(v[:-1]) else 0 for i in range(n)] if tag[4:] in BOOL_SETS else v[:-1])
    elif tag.startswith("idx."): out["items"].setdefault(int(tag[4:]), {})["layerIndex"] = v["ret"]
    elif tag.startswith("f."):
        _, t, f = tag.split(".", 2); out["items"].setdefault(int(t), {})[f] = v["ret"]
os.makedirs(os.path.join(HERE, "..", "data"), exist_ok=True)
json.dump(out, open(os.path.join(HERE, "..", "data", "sort_tables_%d_%d.json" % (lo, hi)), "w"), indent=0, sort_keys=True)
print("types", len(out["items"]), "counts", out.get("ItemID.Count"), out.get("BuffID.Count"), out.get("layerCount"))
