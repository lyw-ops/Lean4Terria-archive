"""Container-UI fixtures: open a container natively, then fire one ChestUI button the way ChestUI.DrawButton does on a
click frame (player.mouseInterface = true; Main.mouseLeft && Main.mouseLeftRelease; switch(ID) -> the ChestUI method).
Hit-testing of the button needs the MouseText font (absent on the server build), so the click is the dispatch only."""
from banklib import *
BUTTON = {0: ("LootAll", []), 1: ("DepositAll", []), 2: ("QuickStack", [("bool", False)]), 3: ("Restock", []),
          4: ("SortChest", []), 5: ("RenameChest", []), 6: ("RenameChestCancel", [])}
def press_button(s, bid, tag="btn"):
    s.setf("Main", "mouseLeft", "bool", True); s.setf("Main", "mouseLeftRelease", "bool", True)
    s.setf("player", "mouseInterface", "bool", True)
    name, args = BUTTON[bid]
    s.callm2(tag, "static", name, args, static_type="Terraria.UI.ItemSorting" if bid == 4 else "Terraria.UI.ChestUI")

def set_inv(s, slot, typ, stack, prefix=0, fav=False):
    s.setinv(slot, typ, stack)
    if prefix: player_reg(s); regf(s, "inventory"); regidx(s, slot); s.callm2("_p", "reg", "Prefix", [("i32", prefix)], ret="bool")
    if fav: player_reg(s); regf(s, "inventory"); regidx(s, slot); regsetf(s, "favorited", "bool", True)
def set_cont(s, holder, slot, typ, stack, prefix=0, fav=False):
    put(s, holder, slot, typ, stack)
    def reg():
        if isinstance(holder, int): chest_item_reg(s, holder, slot)
        else: player_reg(s); regf(s, holder); regf(s, "item"); regidx(s, slot)
    if prefix: reg(); s.callm2("_p", "reg", "Prefix", [("i32", prefix)], ret="bool")
    if fav: reg(); regsetf(s, "favorited", "bool", True)

def dump_cont(s, tag, holder, n=40):
    if isinstance(holder, int): chest_dump(s, tag, holder, range(n))
    else: dump_store(s, tag, holder, n)
def parse_cont(res, tag, holder, n=40):
    if isinstance(holder, int): return parse_chest(res, tag)["items"]
    return parse_store(res, tag, holder, n)
def compact(L): return [[x["slot"], x["type"], x["stack"], x["prefix"], int(x["favorited"])] for x in L]

def open_dresser21(inv_fix, cont_fix, name, extra_pre=None):
    """dungeon room (x 3213 / floor 604, seed42 copy), dresser 21 (3218,602) opened by native right-click"""
    def pre(s):
        clear_chest(s, 21)
        for a in cont_fix: set_cont(s, 21, *a)
        for a in inv_fix: set_inv(s, *a)
        if extra_pre: extra_pre(s)
    f = Session([], box=(3212, 600, 3221, 604), name=name, chests=True, pre=pre, **STAND)
    for _ in range(10): f.tick("settle")
    f.tick("hover", (), (3218, 602)); f.tick("rclick", {"MouseRight"}, (3218, 602))
    for _ in range(3): f.tick("open", (), (3218, 602))
    return f, 21

def open_void_vault(inv_fix, cont_fix, name, extra_pre=None):
    """spawn meadow (x 2055 / floor 296): Void Vault 4076 placed natively at (2060,295), opened by native right-click"""
    def pre(s):
        for a in cont_fix: set_cont(s, "bank4", *a)
        for a in inv_fix: set_inv(s, *a)
        if extra_pre: extra_pre(s)
    f = Session([(9, 4076, 1)], box=(2058, 292, 2062, 296), name=name, chests=True, pre=pre, stand=2055, floor=296)
    for _ in range(10): f.tick("settle")
    f.tick("select_vault", {"Hotbar10"})
    for _ in range(3): f.tick("idle")
    for _ in range(15): f.tick("place_vault", {"MouseLeft"}, (2060, 295))
    for _ in range(5): f.tick("idle", (), (2059, 295))
    f.tick("hover", (), (2059, 295)); f.tick("rclick", {"MouseRight"}, (2059, 295))
    for _ in range(3): f.tick("open", (), (2059, 295))
    return f, "bank4"

def run_button(opener, name, inv_fix, cont_fix, bid, doc, extra_pre=None, after=None):
    f, holder = opener(inv_fix, cont_fix, name, extra_pre)
    s = f.s
    s.getf("chest_open", "player", "chest", "i32"); s.gets("pinv", "Terraria.Main", "playerInventory", "bool")
    dump_store(s, "inv0", "inventory", 58); dump_cont(s, "c0", holder); s.mouseitem("m0")
    press_button(s, bid)
    if after: after(s)
    dump_store(s, "inv1", "inventory", 58); dump_cont(s, "c1", holder); s.mouseitem("m1")
    box0, ticks = f.run(); r = dict(f.res)
    return dict(scenario=name, doc=doc, button=BUTTON[bid][0], container=holder if isinstance(holder, str) else "Main.chest[%d]" % holder,
                player_chest=r["chest_open"], inventory_open=r["pinv"],
                inventory_before=compact(parse_store(f.res, "inv0", "inventory", 58)), container_before=compact(parse_cont(f.res, "c0", holder)),
                inventory_after=compact(parse_store(f.res, "inv1", "inventory", 58)), container_after=compact(parse_cont(f.res, "c1", holder)),
                mouse_before=list(r["m0"]), mouse_after=list(r["m1"]), res=f.res)

def gets_str(s, tag, aqtype, field):
    s.b += bytes([64]) + bstr(aqtype + ", TerrariaServer") + bstr(field) + bytes([7]); s.plan.append((tag, ("str",)))
