"""Void Bag / Void Vault pickup-overflow probe helpers (vanilla 1.4.5.8 TerrariaServer.exe in the private Mono host).

Fixture: private copy work/seed42_tree.wld of source/seed42_small.wld, new Classic local player 1 (Main.myPlayer = 1),
standing on the flat spawn meadow (stand x 2055, floor 296 -> position (32880, 4694)). Everything below is written
through vanilla API calls or reflection field writes on the in-memory objects; no game file is modified.

Per tick, in the order of one vanilla frame (Main.DoUpdateInWorld_Inner, other stages omitted):
  PRE    : snapshot (inventory 0-57, bank4 0-39 with favorites, Main.mouseItem, world items, IsVoidVaultEnabled,
           useVoidBag(), ItemSpace(Main.item[k]) for the watched world items)
  UPDATE : Main.SwapRandom("UpdatePlayers"); KeyStatus <- held keys; Main.player[1].Update(1)
           (IL_055e set_IsVoidVaultEnabled(HasItem(4131)) ... IL_6b2e GrabItems -> PickupItem -> GetItem / PullItem_*)
  POST   : the same snapshot
  ITEMS  : Main.SwapRandom("UpdateItems"); Main.instance.UpdateWorld_Items()
  AFTER  : world items again (motion after WorldItem.UpdateItem)
"""
import json, struct, hashlib, os
from banklib import *

STAND, FLOOR = 2055, 296
PX, PY = STAND * 16.0, FLOOR * 16.0 - 42.0
OPEN_BAG, CLOSED_BAG = 4131, 5325
WF = [("position", "vec2"), ("velocity", "vec2"), ("width", "i32"), ("height", "i32"), ("beingGrabbed", "bool"),
      ("grabDelayTime", "i32"), ("playerIndexTheItemIsReservedFor", "i32"), ("timeSinceItemSpawned", "i32"),
      ("shimmered", "bool"), ("shimmerTime", "f32")]
PF = [("position", "vec2"), ("velocity", "vec2"), ("width", "i32"), ("height", "i32"), ("itemAnimation", "i32"),
      ("goldRing", "bool"), ("manaMagnet", "bool"), ("lifeMagnet", "bool"), ("treasureMagnet", "bool"),
      ("preventAllItemPickups", "bool"), ("defaultItemGrabRange", "i32"), ("chest", "i32")]


def regset(s, field, kind, value):
    """op 78 REGSETF on L_REG (this round's host adds kinds 2 f32 and 3 Vector2)"""
    k = {"bool": 0, "i32": 1, "f32": 2, "vec2": 3, "u8": 4, "str": 7}[kind]
    s.b += bytes([78]) + bstr(field) + bytes([k])
    if kind == "bool": s.b += struct.pack("<?", value)
    elif kind == "i32": s.b += struct.pack("<i", value)
    elif kind == "f32": s.b += struct.pack("<f", value)
    elif kind == "vec2": s.b += struct.pack("<ff", *value)
    elif kind == "u8": s.b += struct.pack("<B", value)
    else: s.b += bstr(value)


def wi_reg(s, i): sf2reg(s, "Terraria.Main", "item"); regidx(s, i)


def spawn_item(s, tag, typ, stack, pos, vel=(0.0, 0.0), slot=0, prefix=0):
    """vanilla Item.NewItem(source=null, X, Y, 0, 0, type, stack, then null = default for the 5 trailing parameters
    (the 8th is a Terraria.NewItemOwnership enum in 1.4.5.8), then grabDelayTime = 0
    (centres the hitbox on (X, Y) and draws a random velocity from Main.rand), then the fixture overwrites position and
    velocity with exact Float32 values. `slot` is the Main.item index NewItem is expected to use (first free one)."""
    s.callm2(tag, "static", "NewItem", [("null", None), ("i32", int(pos[0])), ("i32", int(pos[1])), ("i32", 0), ("i32", 0),
             ("i32", typ), ("i32", stack)] + [("null", None)] * 5,
             ret="i32", static_type="Terraria.Item")
    wi_reg(s, slot); regset(s, "position", "vec2", pos)
    wi_reg(s, slot); regset(s, "velocity", "vec2", vel)
    wi_reg(s, slot); regset(s, "grabDelayTime", "i32", 0)


def set_inv(s, slot, typ, stack, fav=False, prefix=0):
    s.setinv(slot, typ, stack)
    if prefix: s.invprefix("_pfx", slot, prefix)
    if fav: player_reg(s); regf(s, "inventory"); regidx(s, slot); regset(s, "favorited", "bool", True)


def set_vault(s, slot, typ, stack, fav=False):
    put(s, "bank4", slot, typ, stack, fav)


def reset(s, inv, vault, mouse=None, items_clear=True, inventory_open=False):
    """inv / vault: dict slot -> (type, stack[, fav]). Clears all other slots."""
    if items_clear: s.clear_items()
    for k in range(58):
        v = inv.get(k)
        if v: set_inv(s, k, v[0], v[1], fav=len(v) > 2 and v[2])
        else: s.setinv(k, 0, 0)
    for k in range(40):
        v = vault.get(k)
        if v: set_vault(s, k, v[0], v[1], fav=len(v) > 2 and v[2])
        else: put(s, "bank4", k, 0, 0)
    s.setmouse(*(mouse or (0, 0)))
    s.setf("Main", "playerInventory", "bool", inventory_open)
    teleport(s, STAND, FLOOR)
    s.setf("player", "itemAnimation", "i32", 0)


def snapshot(s, tag, watch=(0,), vault=True):
    s.dumpinv(tag + ".inv")
    s.mouseitem(tag + ".mouse")
    if vault:
        for k in range(40):
            for f in ("type", "stack", "prefix", "favorited"):
                item_field(s, "bank4", k, f, "%s.v.%d.%s" % (tag, k, f))
    s.callm2(tag + ".vv", "player", "get_IsVoidVaultEnabled", [], ret="bool")
    s.callm2(tag + ".uvb", "player", "useVoidBag", [], ret="bool")
    s.items(tag + ".items")
    s.defsnap([("witem", n, k) for n, k in WF])
    for i in watch:
        s.snapi("%s.w%d" % (tag, i), i)
        # ItemSpace(WorldItem) -> ItemSpaceStatus {CanTakeItem, ItemIsGoingToVoidVault}; CanVoidVaultAccept(Item)
        for fld in ("CanTakeItem", "ItemIsGoingToVoidVault"):
            wi_reg(s, i); s.callm2("_is", "player", "ItemSpace", [("reg", None)], ret="reg"); regf(s, fld)
            s.callm2("%s.is%d.%s" % (tag, i, fld), "reg", "ToString", [], ret="str")
        wi_reg(s, i); s.callm2("_in", "reg", "get_inner", [], ret="reg")
        s.callm2("%s.cva%d" % (tag, i), "player", "CanVoidVaultAccept", [("reg", None)], ret="bool")
        for fld in ("prefix", "uniqueStack", "favorited"):
            wi_reg(s, i); s.callm2("_in", "reg", "get_inner", [], ret="reg"); regf(s, fld)
            s.callm2("%s.wi%d.%s" % (tag, i, fld), "reg", "ToString", [], ret="str")
    s.defsnap([("player", n, k) for n, k in PF]); s.snap(tag + ".p")


def parse_snapshot(r, tag, watch=(0,), vault=True):
    o = {}
    o["inventory"] = [[i, t, st, pr] for i, (t, st, pr) in enumerate(r[tag + ".inv"]) if t or st]
    o["mouseItem"] = list(r[tag + ".mouse"])
    if vault:
        v = []
        for k in range(40):
            t = int(r["%s.v.%d.type" % (tag, k)]["ret"]); st = int(r["%s.v.%d.stack" % (tag, k)]["ret"])
            fav = r["%s.v.%d.favorited" % (tag, k)]["ret"] == "True"; pr = int(r["%s.v.%d.prefix" % (tag, k)]["ret"])
            if t or st: v.append([k, t, st] + (["prefix=%d" % pr] if pr else []) + (["fav"] if fav else []))
        o["bank4"] = v
    o["IsVoidVaultEnabled"] = r[tag + ".vv"]["ret"]
    o["useVoidBag"] = r[tag + ".uvb"]["ret"]
    o["world_items"] = [[d["slot"], d["type"], d["stack"]] for d in r[tag + ".items"]]
    for i in watch:
        w = {k.replace("witem.", ""): x for k, x in r["%s.w%d" % (tag, i)].items()}
        w["ItemSpace"] = {f: r["%s.is%d.%s" % (tag, i, f)]["ret"] == "True" for f in ("CanTakeItem", "ItemIsGoingToVoidVault")}
        w["CanVoidVaultAccept"] = r["%s.cva%d" % (tag, i)]["ret"]
        w["inner"] = {"prefix": int(r["%s.wi%d.prefix" % (tag, i)]["ret"]), "uniqueStack": r["%s.wi%d.uniqueStack" % (tag, i)]["ret"] == "True",
                      "favorited": r["%s.wi%d.favorited" % (tag, i)]["ret"] == "True"}
        o["w%d" % i] = w
    p = r[tag + ".p"]
    o["player"] = {k: p[k] for k in ("position", "position_bits", "velocity", "velocity_bits", "width", "height", "itemAnimation")}
    return o


def tick(s, tag, keys=(), watch=(0,), vault=True, mouse_tile=(STAND + 3, FLOOR - 6)):
    snapshot(s, tag + ".pre", watch, vault)
    ntick(s, set(keys), mouse_tile)
    snapshot(s, tag + ".post", watch, vault)
    s.swap("UpdateItems"); s.callm("ui", "maininst", "UpdateWorld_Items", [])
    s.items(tag + ".after.items")
    s.defsnap([("witem", n, k) for n, k in WF])
    for i in watch: s.snapi("%s.after.w%d" % (tag, i), i)


def parse_tick(r, tag, watch=(0,), vault=True):
    o = {"pre": parse_snapshot(r, tag + ".pre", watch, vault), "post": parse_snapshot(r, tag + ".post", watch, vault)}
    o["after_items"] = {"world_items": [[d["slot"], d["type"], d["stack"]] for d in r[tag + ".after.items"]]}
    for i in watch:
        o["after_items"]["w%d" % i] = {k.replace("witem.", ""): x for k, x in r["%s.after.w%d" % (tag, i)].items()}
    return o


def new_session():
    s = CStream()
    setup_native(s, [], STAND, FLOOR, WORLD)
    sets(s, "Terraria.Player+Settings", "CraftFromNearbyChests", "bool", True)
    return s


def run_session(name, s):
    res, log = run_named(name, s)
    return dict(res), log


def world_sha():
    return hashlib.sha256(open(WORLD, "rb").read()).hexdigest()
