import json, sys
D = json.load(open(sys.argv[1])); F = D["flat"]
def it(p): return "%d:%d%s" % (F[p+".type"], F[p+".stack"], "*" if F[p+".favorited"] else "")
k = 0
for part, st in D["steps"]:
    t = "s%d" % k; k += 1
    if t + ".guide.type" not in F: continue
    if st[0] == "recipes" and k > 60 and k < 4200: continue
    inv = [x for x in F[t+".inv"] if x[0]]
    av = ""
    if t + ".avail" in F: av = " avail[%d]=%s" % (F[t+".numAvailableRecipes"], F[t+".avail"][:min(8, F[t+".numAvailableRecipes"])])
    print(t, part, " ".join(st), "| guide", it(t+".guide"), "mouse", it(t+".mouse"), "inv10-14", [it("%s.slot%d" % (t, j)) for j in (10,11,12,13,14)],
          "focus", F[t+".focusRecipe"], "split", F[t+".stackSplit"], "prev", int(F[t+"._preventCraftingBecauseClickWasUsedToChangeFocusedRecipe"]),
          "menu", int(F[t+".InGuideCraftMenu"]), int(F[t+".playerInventory"]), "talk", F[t+".talkNPC"], "co", F[t+".cursorOverride"], av,
          ("items %d" % len([x for x in F.get(t+".items", []) if x])) if t+".items" in F else "")
