import os, json
from rlib import RStream
import blib
from blib import HOST, OSX, HERE, load_replica, WHO
from droplib import client_init
from hostio import run_host
s = RStream(); load_replica(s); client_init(s); s.callstatic("Terraria.Map.MapHelper", "Initialize")
s.new_player(); s.register(WHO); s.setf("player", "active", "bool", True); s.spawn(1); s.setf("Main", "myPlayer", "i32", WHO)
s.getf("pos", "player", "position", "vec2")
s.gets("grid", "Terraria.Player+Settings", "CraftingGridControl", "i32")
s.gets("nearby", "Terraria.Player+Settings", "CraftFromNearbyChests", "bool")
s.callm2s("x", "Terraria.Recipe", "CollectItemsFromChests", []) if False else None
s.player_reg(); s.callm2("x", "static", "CollectItemsToCraftWithFrom", [("player", None)], static_type="Terraria.Recipe")
s.sf2reg("Terraria.Recipe", "_recipeChests"); s.dumpreg("chests_spawn")
s.setf("player", "position", "vec2", (51408.0, 9622.0))
s.callm2("x", "static", "CollectItemsToCraftWithFrom", [("player", None)], static_type="Terraria.Recipe")
s.sf2reg("Terraria.Recipe", "_recipeChests"); s.dumpreg("chests_dungeon")
s.sf2reg("Terraria.UI.CraftingUI", "_lastFilter"); s.dumpreg("lastFilter")
data, log, ok = run_host(HOST, OSX, os.path.join(HERE, "work"), "fixture_probe", s.end(), check=False)
if not ok: raise SystemExit(log[-3000:])
by = dict(s.decode(data))
print(by["pos"], by["grid"], by["nearby"], by["lastFilter"])
for k in ("chests_spawn", "chests_dungeon"):
    print(k, [(c.get("x"), c.get("y"), c.get("bankChest"), [it["$item"][:2] for it in c["item"] if it["$item"][0]][:6], sorted(f for f in c if f not in ("item",))) for c in by[k]])
