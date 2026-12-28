"""Shared fixtures for the dungeon room of the seed42 copy (x 3188-3225, rows 599-603, floor y 604).
Containers near the stand point x 3213 / floor 604 (player.position = (51408, 9622)):
  chest 8  (3203,602) tile 21 frameX 972  locked (biome chest)      chest 6 (3225,592) tile 21 frameX 864 locked
  chest 5  (3237,628) tile 21 frameX 828  locked                     dresser 21 (3218,602) tile 88, unlocked
  dresser 24 (3198,635) tile 88, unlocked (other room, behind solid blocks)
All item edits below are test fixtures made through vanilla API calls (Item.netDefaults, field writes), not file edits."""
from flowlib import *
STAND = dict(stand=3213, floor=604)
POS = (3213 * 16.0, 604 * 16.0 - 42.0)
CHESTS = {5: (3237, 628), 6: (3225, 592), 8: (3203, 602), 13: (3242, 629), 16: (3192, 549), 21: (3218, 602), 24: (3198, 635)}

def player_reg(s): sf2reg(s, "Terraria.Main", "player"); regidx(s, 1)
def put(s, holder, slot, typ, stack, fav=False):
    """holder: chest index (int) or 'bank'/'bank2'/'bank3'/'bank4' of player 1"""
    def item():
        if isinstance(holder, int): chest_item_reg(s, holder, slot)
        else: player_reg(s); regf(s, holder); regf(s, "item"); regidx(s, slot)
    item(); s.callm2("_nd", "reg", "netDefaults", [("i32", typ)])
    item(); regsetf(s, "stack", "i32", stack)
    if fav: item(); regsetf(s, "favorited", "bool", True)
def clear_chest(s, idx, n=40):
    for k in range(n): put(s, idx, k, 0, 0)
def unlock(s, idx, tag="unlock"):
    x, y = CHESTS[idx]; s.callm2(tag, "static", "Unlock", [("i32", x), ("i32", y)], ret="bool", static_type="Terraria.Chest")
def place_tile(s, x, y, typ, tag="place", style=0):
    s.callm2(tag, "static", "PlaceTile", [("i32", x), ("i32", y), ("i32", typ), ("bool", True), ("bool", False), ("i32", -1), ("i32", style)], ret="bool", static_type="Terraria.WorldGen")
def place_object(s, x, y, typ, tag="place", style=0):
    """vanilla WorldGen.PlaceObject(x, y, type, mute, style, alternate, random, direction) - TileObjectData placement"""
    s.callm2(tag, "static", "PlaceObject", [("i32", x), ("i32", y), ("i32", typ), ("bool", True), ("i32", style), ("i32", 0), ("i32", -1), ("i32", -1)], ret="bool", static_type="Terraria.WorldGen")
def raw_piggy(s, x, y):
    """raw tile fixture (op 2 SETTILE, replaces the Tile objects, wall lost): a piggy bank 29 at (x,y)+(x+1,y), frames
    (0,0)/(18,0). WorldGen.PlaceObject/PlaceTile refused tile 29 in this host, so the bank is written directly."""
    s.tile(dict(x=x, y=y, type=29, frameX=0, frameY=0)); s.tile(dict(x=x + 1, y=y, type=29, frameX=18, frameY=0))
def kill_tile(s, x, y, tag="kill"):
    s.callm2(tag, "static", "KillTile", [("i32", x), ("i32", y), ("bool", False), ("bool", False), ("bool", True)], static_type="Terraria.WorldGen")

def recipe_chests(s, tag, collect=True):
    """[Recipe.CollectItemsFromChests(player 1)], then Recipe._recipeChests in order (op 79): [{index, bankChest, x, y}]"""
    if collect: s.callm2(tag + ".collect", "static", "CollectItemsFromChests", [("player", None)], static_type="Terraria.Recipe")
    s.b += bytes([79]); s.plan.append((tag, ("chestlist",)))
def owned(s, tag, typ=9):
    """Recipe._ownedItems[typ] after the last CollectItems* (absent -> 0)"""
    sf2reg(s, "Terraria.Recipe", "_ownedItems"); s.callm2(tag + ".has", "reg", "ContainsKey", [("i32", typ)], ret="bool")
def collect_all(s, tag):
    s.callm2(tag + ".cw", "static", "CollectItemsToCraftWithFrom", [("player", None)], static_type="Terraria.Recipe")
    sf2reg(s, "Terraria.Recipe", "_ownedItems"); s.callm2(tag + ".dict", "reg", "ToString", [], ret="str")
