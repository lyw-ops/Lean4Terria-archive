"""Lean OriginalRecipeCatalog vs the 1.4.5.8 runtime.
1. catalog: parsed Data.packed vs out/catalog.json, field by field, and Lean quickLookup vs vanilla requiredItemQuickLookup;
2. scenarios: per vanilla capture, the available list (Main.availableRecipe[0..numAvailableRecipes), order included),
   _ownedItems (every key incl. group fake ids), adjTile, adjWaterSource / adjHoney / adjLava / alchemyTable.
usage: compare.py [name ...]   -> out/compare.log
"""
import os, sys, json, subprocess
from scenarios import SCENARIOS
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "..", "out")
BIN = os.path.join(HERE, "..", "replay", ".lake", "build", "bin", "recipe-replay")
WORLD = os.path.join(HERE, "work", "seed42_recipes.wld")
os.makedirs(os.path.join(OUT, "lean"), exist_ok=True)
lines, ok_all = [], True
r = subprocess.run([BIN, "catalog", os.path.join(OUT, "catalog.json"), os.path.join(OUT, "lean", "catalog-check.json")], capture_output=True, text=True)
c = json.load(open(os.path.join(OUT, "lean", "catalog-check.json")))
ok = r.returncode == 0 and not c["mismatches"]; ok_all &= ok
lines.append("catalog              %s  %d recipes, %d groups, %d quick lookups; mismatches %s" % (
    "PASS" if ok else "FAIL", c["recipes"], c["groups"], c["lookups"], c["mismatches"][:10]))
names = sys.argv[1:] or list(SCENARIOS)
npass = 0
for n in names:
    vp = os.path.join(OUT, "vanilla", n + ".json"); lp = os.path.join(OUT, "lean", n + ".json")
    sc = SCENARIOS[n]
    pristine = not (sc.get("stations") or sc.get("tiles") or sc.get("liquids"))
    r = subprocess.run([BIN, "scenario", vp, lp] + ([WORLD] if pristine else []), capture_output=True, text=True)
    if r.returncode: lines.append("%-20s FAIL replay %s" % (n, r.stderr[:300])); ok_all = False; continue
    v, l = json.load(open(vp)), json.load(open(lp))
    bad = []
    if v["available"] != l["available"]:
        sv, sl = set(v["available"]), set(l["available"])
        bad.append("available %d/%d vanilla-only %s lean-only %s" % (len(v["available"]), len(l["available"]), sorted(sv - sl)[:8], sorted(sl - sv)[:8]))
    if not v["guideItem"] or v["guideItem"][0] == 0:
        if v["owned"] != l["owned"]:
            keys = sorted(set(v["owned"]) | set(l["owned"]), key=int)
            bad.append("owned %s" % [(k, v["owned"].get(k), l["owned"].get(k)) for k in keys if v["owned"].get(k) != l["owned"].get(k)][:8])
    if v["region"] != l["region"]: bad.append("region %s / %s" % (v["region"], l["region"]))
    if v["adjTile"] != l["adjTile"]: bad.append("adjTile %s / %s" % (v["adjTile"], l["adjTile"]))
    if pristine:
        we = l["worldEnv"]; vf = v["flags"]
        if we != [v["adjTile"], [vf["adjWaterSource"], vf["adjHoney"], vf["adjLava"]]]: bad.append("envAt(world) %s" % we)
    for f in ("adjWaterSource", "adjHoney", "adjLava", "alchemyTable"):
        if v["flags"][f] != l["flags"][f]: bad.append("%s %s/%s" % (f, v["flags"][f], l["flags"][f]))
    ok = not bad; npass += ok; ok_all &= ok
    lines.append("%-21s %s  %4d available  owned %3d keys  sources %d  adjTile %2d%s%s" % (
        n, "PASS" if ok else "FAIL", len(v["available"]), len(v["owned"]), len(v["recipeChests"]), len(v["adjTile"]),
        "  +envAt(world)" if pristine else "",
        ("\n    " + "\n    ".join(bad)) if bad else ""))
lines.append("%d/%d scenarios match" % (npass, len(names)))
print("\n".join(lines)); open(os.path.join(OUT, "compare.log"), "w").write("\n".join(lines) + "\n")
sys.exit(0 if ok_all else 1)
