"""Vanilla 1.4.5.8 available-recipe captures: Recipe.UpdateRecipeList() called directly (1.4.5.8 has no
Recipe.FindRecipes; UpdateRecipeList is its successor and the only entry the crafting UI uses).

One host process per scenario, on the private seed42 copy (probe/work/seed42_recipes.wld, read only):
  load replica (blib.load_replica) -> client stubs, MapHelper -> local player 1 (new Classic character) spawned ->
  fixture position -> station tiles (SETTILE) / liquids (SETLIQ) / chest, bank and inventory contents / flags ->
  player.AdjTiles() (what Player.Update does through UpdateNearbyCraftingTiles while the inventory is open) ->
  Main.playerInventory = true -> Recipe.UpdateRecipeList() -> capture.

Captured (all straight from the runtime): Main.numAvailableRecipes and Main.availableRecipe, Recipe._ownedItems,
Recipe._recipeChests (every container with its items, in order), player.inventory (59), player.adjTile,
adjWaterSource / adjHoney / adjLava / alchemyTable, ZoneSnow, ZoneGraveyard, unlockedBiomeTorches,
SpecialSeedFeatures.Mechdusa, Main.guideItem, CraftingUI.RecipeFilterHack, Settings.CraftFromNearbyChests, the
AdjTiles region (TileReachCheckSettings.Simple.GetTileRegion) and its tiles (type, active, liquid, liquid type).
"""
import os, json, struct, time, sys
from rlib import RStream
import blib
from blib import HOST, OSX, HERE, load_replica, WHO
from droplib import client_init
from hostio import run_host

OUT = os.path.join(HERE, "..", "out", "vanilla"); os.makedirs(OUT, exist_ok=True)
FIX = {"spawn": None, "dungeon": (51408.0, 9622.0)}
TILE = {"spawn": (2101, 304), "dungeon": (3213, 601)}      # player tile (x of the left edge, y of the top)
DRESSERS = {"near": 0, "far": 1}                           # positions in the dungeon _recipeChests (filled below)


def station_cells(fixture, n):
    """free-standing cells inside the AdjTiles region: rows above the head, then rows under the feet"""
    px, py = TILE[fixture]
    rows = [py - 3, py - 2, py + 3, py + 4]
    return [(px - 4 + (k % 10), rows[k // 10]) for k in range(n)]


def build(sc):
    s = RStream(); load_replica(s); client_init(s); s.callstatic("Terraria.Map.MapHelper", "Initialize")
    s.new_player(); s.register(WHO); s.setf("player", "active", "bool", True); s.spawn(1); s.setf("Main", "myPlayer", "i32", WHO)
    fx = sc.get("fixture", "spawn")
    if FIX[fx]: s.setf("player", "position", "vec2", FIX[fx])
    for (x, y), t in zip(station_cells(fx, len(sc.get("stations", []))), sc.get("stations", [])):
        s.tile(dict(x=x, y=y, type=t, active=True))
    for x, y, amt, lt in sc.get("liquids", []):
        px, py = TILE[fx]; s.setliq(px + x, py + y, amt, lt)
    for x, y, t in sc.get("tiles", []):
        px, py = TILE[fx]; s.tile(dict(x=px + x, y=py + y, type=t, active=True))
    for slot, item, n in sc.get("inv", []): s.setinv(slot, item, n)
    for idx, items in sc.get("chests", {}).items():
        for j, item, n in items: s.set_slot([("sf", "Terraria.Main", "chest"), ("i", idx), ("f", "item")], j, item, n)
    for bank, items in sc.get("banks", {}).items():
        for j, item, n in items:
            s.player_reg(); s.set_slot([("f", bank), ("f", "item")], j, item, n)
    if "nearby" in sc: s.sets("Terraria.Player+Settings", "CraftFromNearbyChests", "bool", sc["nearby"])
    if "chest" in sc: s.setf("player", "chest", "i32", sc["chest"])
    for name, v in sc.get("player_bools", {}).items(): s.setf("player", name, "bool", v)
    for name, v in sc.get("setters", {}).items(): s.callm2("x", "player", "set_" + name, [("bool", v)])
    for name, v in sc.get("main_bools", {}).items(): s.setf("Main", name, "bool", v)
    if sc.get("guide"):
        s.sf2reg("Terraria.Main", "guideItem"); s.callm2("x", "reg", "SetDefaults", [("i32", sc["guide"]), ("null", None)])
    s.callm2("x", "player", "AdjTiles", [])
    s.setf("Main", "playerInventory", "bool", True)
    s.callm2s("x", "Terraria.Recipe", "UpdateRecipeList", [])
    # capture
    s.gets("num", "Terraria.Main", "numAvailableRecipes", "i32")
    s.sf2reg("Terraria.Main", "availableRecipe"); s.dumpreg("available")
    s.sf2reg("Terraria.Recipe", "_ownedItems"); s.dumpreg("owned")
    s.sf2reg("Terraria.Recipe", "_recipeChests"); s.dumpreg("recipeChests")
    s.player_reg(); s.regf("inventory"); s.dumpreg("inventory")
    s.player_reg(); s.regf("adjTile"); s.dumpreg("adjTile")
    for f in ("adjWaterSource", "adjHoney", "adjLava", "alchemyTable", "unlockedBiomeTorches"):
        s.getf(f, "player", f, "bool")
    s.getf("chest", "player", "chest", "i32")
    s.getf("position", "player", "position", "vec2")
    for g in ("ZoneSnow", "ZoneGraveyard"): s.callm2(g, "player", "get_" + g, [], ret="bool")
    s.callm2("Mechdusa", "static", "get_Mechdusa", [], ret="bool", static_type="Terraria.GameContent.SpecialSeedFeatures")
    s.callm2("filter", "static", "get_RecipeFilterHack", [], ret="reg", static_type="Terraria.UI.CraftingUI"); s.dumpreg("filterHack")
    s.gets("nearby", "Terraria.Player+Settings", "CraftFromNearbyChests", "bool")
    s.sf2reg("Terraria.Main", "guideItem"); s.dumpreg("guideItem")
    s.sf2reg("Terraria.DataStructures.TileReachCheckSettings", "Simple")
    s.callm2("x", "reg", "GetTileRegion", [("player", None), ("i32", 0)], ret="reg"); s.dumpreg("region")
    return s


def run(sc):
    s = build(sc)
    # the region is only known after the run: a second, read-only pass dumps its tiles
    t0 = time.time()
    data, log, ok = run_host(HOST, OSX, os.path.join(HERE, "work"), sc["name"], s.end(), check=False)
    if not ok: raise SystemExit("host failed: %s\n%s" % (sc["name"], "\n".join(l for l in log.splitlines() if "xception" in l)[:3000]))
    by = dict(s.decode(data))
    reg = by["region"]
    x0, y0, x1, y1 = reg["X"], reg["Y"], reg["X"] + reg["Width"], reg["Y"] + reg["Height"]
    s2 = build(sc); s2.dumptiles("tiles", x0, y0, x1, y1)
    data2, log2, ok2 = run_host(HOST, OSX, os.path.join(HERE, "work"), sc["name"] + ".tiles", s2.end(), check=False)
    if not ok2: raise SystemExit("host failed (tiles): " + sc["name"])
    by2 = dict(s2.decode(data2))
    assert by2["available"] == by["available"] and by2["owned"] == by["owned"], "second pass differs"
    raw = by2["tiles"]; cells = []
    k = 0
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            t, fl, sl, liq, lt, fx, fy, wall = struct.unpack_from("<HBBBBhhH", raw, 12 * k); k += 1
            if fl & 1 or liq: cells.append([x, y, t if fl & 1 else -1, liq, lt])
    for k in ("cmd", "res"):
        for n in (sc["name"], sc["name"] + ".tiles"):
            try: os.remove(os.path.join(HERE, "work", "%s.%s.bin" % (n, k)))
            except OSError: pass
    num = by["num"]
    out = dict(name=sc["name"], note=sc.get("note", ""), scenario={k: v for k, v in sc.items() if k not in ("name", "note", "chests")},
               chestFills={str(k): v for k, v in sc.get("chests", {}).items()},
               available=by["available"][:num], numAvailableRecipes=num,
               owned={str(kv["key"]): kv["value"] for kv in by["owned"]},
               recipeChests=[dict(index=c["index"], x=c["x"], y=c["y"], bankChest=c["bankChest"], maxItems=c["maxItems"],
                                  items=[it["$item"] for it in c["item"]]) for c in by["recipeChests"]],
               inventory=[it["$item"] for it in by["inventory"]],
               adjTile=[i for i, b in enumerate(by["adjTile"]) if b],
               flags={f: by[f] for f in ("adjWaterSource", "adjHoney", "adjLava", "alchemyTable", "unlockedBiomeTorches",
                                          "ZoneSnow", "ZoneGraveyard", "Mechdusa", "nearby")},
               playerChest=by["chest"], position=by["position"], filterHack=by["filterHack"], guideItem=by["guideItem"]["$item"] if by["guideItem"] else None,
               region=[x0, y0, x1, y1], regionCells=cells, host_seconds=round(time.time() - t0, 1))
    json.dump(out, open(os.path.join(OUT, sc["name"] + ".json"), "w"))
    return out
