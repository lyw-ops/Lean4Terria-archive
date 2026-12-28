"""Pass 1: the raw runtime recipe tables of 1.4.5.8 (Classic, dedicated host, en-US), reflectively dumped.
out/raw/recipes.raw.json   Main.recipe[0..maxRecipes)  (every instance field of every Recipe)
out/raw/groups.raw.json    RecipeGroup.recipeGroups    (KeyValuePair<int, RecipeGroup>, every field; GetText invoked)
out/raw/tilecountsas.raw.json  Recipe.TileCountsAs ; out/raw/statics.json numRecipes, maxRecipes, ...
"""
import os, json, time
from rlib import RStream
from blib import HOST, OSX, HERE
from hostio import run_host
OUT = os.path.join(HERE, "..", "out", "raw"); os.makedirs(OUT, exist_ok=True)

s = RStream()
s.info(); s.setf("Main", "dedServ", "bool", True); s.new_main()
s.callstatic("Terraria.Lang", "InitializeLegacyLocalization"); s.callmain("Initialize")
s.setlang_en()
for typ, f in (("Terraria.Recipe", "numRecipes"), ("Terraria.Recipe", "maxRecipes"), ("Terraria.Recipe", "maxRequirements"),
               ("Terraria.RecipeGroup", "FakeItemIdOffset"), ("Terraria.RecipeGroup", "nextRecipeGroupIndex")):
    s.gets(f, typ, f, "i32")
s.sf2reg("Terraria.Main", "recipe"); s.dumpreg("recipes")
s.sf2reg("Terraria.RecipeGroup", "recipeGroups"); s.dumpreg("groups")
s.sf2reg("Terraria.Recipe", "TileCountsAs"); s.dumpreg("tilecountsas")
s.sf2reg("Terraria.Recipe", "TileUsedInRecipes"); s.dumpreg("tileused")
t = time.time()
data, log, ok = run_host(HOST, OSX, os.path.join(HERE, "work"), "catalog_raw", s.end(), check=False)
if not ok: raise SystemExit(log[-6000:])
by = dict(s.decode(data))
json.dump({k: by[k] for k in ("numRecipes", "maxRecipes", "maxRequirements", "FakeItemIdOffset", "nextRecipeGroupIndex")},
          open(os.path.join(OUT, "statics.json"), "w"), indent=1)
for k in ("recipes", "groups", "tilecountsas", "tileused"):
    json.dump(by[k], open(os.path.join(OUT, k + ".raw.json"), "w"))
print("host %.1fs" % (time.time() - t), {k: by[k] for k in ("numRecipes", "maxRecipes", "maxRequirements", "FakeItemIdOffset")},
      len(by["recipes"]), len(by["groups"]))
