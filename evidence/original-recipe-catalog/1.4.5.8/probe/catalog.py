"""Pass 2: the machine-readable catalog out/catalog.json from the raw runtime dump (catalog_raw.py), plus en-US item
and tile names, TileID.Sets.CountsAsWaterForCrafting and the group placeholder items read from the same runtime.

Every field below is read from the 1.4.5.8 runtime (Main.recipe after Recipe.SetupRecipes, RecipeGroup.recipeGroups,
Recipe.TileCountsAs); nothing is typed in by hand.  `quickLookup` is vanilla's own Recipe.requiredItemQuickLookup.
"""
import os, json, time
from rlib import RStream
from blib import HOST, OSX, HERE
from hostio import run_host
RAW = os.path.join(HERE, "..", "out", "raw"); OUT = os.path.join(HERE, "..", "out")
st = json.load(open(os.path.join(RAW, "statics.json")))
raw = json.load(open(os.path.join(RAW, "recipes.raw.json")))
groups_raw = json.load(open(os.path.join(RAW, "groups.raw.json")))
tca = json.load(open(os.path.join(RAW, "tilecountsas.raw.json")))
N, FAKE = st["numRecipes"], st["FakeItemIdOffset"]
COND = ["needWater", "needHoney", "needLava", "needSnowBiome", "needGraveyardBiome", "needMechdusa", "needTorchGodsFavor"]
DECRAFT = ["alchemy", "notDecraftable", "crimson", "corruption"]

recipes, items, tiles = [], set(), set()
for i, x in enumerate(raw[:N]):
    req = [it["$item"] for it in x["requiredItem"]]
    k = next((j for j, v in enumerate(req) if v[0] == 0), len(req))
    g = x["acceptedGroups"]; kg = next((j for j, v in enumerate(g) if v < 0), len(g))
    ql = [[e["itemIdOrRecipeGroup"], e["stack"]] for e in x["requiredItemQuickLookup"]]
    kq = next((j for j, v in enumerate(ql) if v[0] == 0), len(ql))
    c = x["createItem"]["$item"]
    rec = dict(index=i, create=[c[0], c[1]], ingredients=[[t, n] for t, n, _ in req[:k]], groups=g[:kg],
               quickLookup=ql[:kq], requiredTile=x["requiredTile"],
               conditions=[f for f in COND if x[f]], decraft={f: x[f] for f in DECRAFT if x[f]})
    if x["customShimmerResults"]:
        rec["decraft"]["customShimmerResults"] = [[it["$item"][0], it["$item"][1]] for it in x["customShimmerResults"]]
    assert c[2] == 0 and all(p == 0 for _, _, p in req[:k])
    recipes.append(rec); items.add(c[0]); items.update(t for t, _, _ in req[:k])
    if x["requiredTile"] >= 0: tiles.add(x["requiredTile"])
assert all(x["createItem"]["$item"][0] == 0 for x in raw[N:])

groups = []
for kv in groups_raw:
    gv = kv["value"]
    groups.append(dict(id=kv["key"], registeredId=gv["<RegisteredId>k__BackingField"], text=gv["GetText"],
                       validItems=gv["ValidItems"], items=gv["Items"], decraftItemId=gv["DecraftItemId"], fakeItemId=FAKE + kv["key"]))
    items.update(gv["ValidItems"])
counts_as = {str(t): v for t, v in enumerate(tca) if v}
for t, v in counts_as.items(): tiles.add(int(t)); tiles.update(v)

# names, water-source tiles, group placeholders
s = RStream(); s.info(); s.setf("Main", "dedServ", "bool", True); s.new_main()
s.callstatic("Terraria.Lang", "InitializeLegacyLocalization"); s.callmain("Initialize"); s.setlang_en()
s.callstatic("Terraria.Map.MapHelper", "Initialize")     # GetRequiredTileName reads the map lookup tables
s.setf("Main", "dedServ", "bool", False)                 # BuildMapAtlas returns early on a dedicated server;
s.callstatic("Terraria.Lang", "BuildMapAtlas")           # the map legend gives Lang.GetMapObjectName (names only)
s.setf("Main", "dedServ", "bool", True)
s.sf2reg("Terraria.ID.TileID+Sets", "CountsAsWaterForCrafting"); s.dumpreg("water")
for it in sorted(items): s.callm2("i%d" % it, "static", "GetItemNameValue", [("i32", it)], ret="str", static_type="Terraria.Lang")
for t in sorted(tiles): s.callm2("t%d" % t, "static", "GetRequiredTileName", [("i32", t)], ret="str", static_type="Terraria.Recipe")
for g in groups:
    s.sf2reg("Terraria.RecipeGroup", "recipeGroups"); s.callm2("reg", "reg", "get_Item", [("i32", g["id"])], ret="reg")
    s.callm2("ph%d" % g["id"], "reg", "GetPlaceholderItemType", [], ret="i32")
t0 = time.time()
data, log, ok = run_host(HOST, OSX, os.path.join(HERE, "work"), "catalog_names", s.end(), check=False)
if not ok: raise SystemExit(log[-6000:])
by = dict(s.decode(data))
for g in groups: g["placeholderItem"] = by["ph%d" % g["id"]]
water = [t for t, b in enumerate(by["water"]) if b]
cat = dict(
    version="1.4.5.8", source="Terraria 1.4.5.8 TerrariaServer runtime (Classic, en-US), Recipe.SetupRecipes",
    numRecipes=N, maxRecipes=st["maxRecipes"], maxRequirements=st["maxRequirements"], fakeItemIdOffset=FAKE,
    recipes=recipes, groups=groups, tileCountsAs=counts_as, countsAsWaterForCrafting=water,
    itemNames={str(i): by["i%d" % i] for i in sorted(items)}, tileNames={str(t): by["t%d" % t] for t in sorted(tiles)})
json.dump(cat, open(os.path.join(OUT, "catalog.json"), "w"), indent=0, ensure_ascii=False)
print("catalog: %d recipes, %d groups, %d items, %d tiles, water %s, host %.1fs" % (len(recipes), len(groups), len(items), len(tiles), water, time.time() - t0))
