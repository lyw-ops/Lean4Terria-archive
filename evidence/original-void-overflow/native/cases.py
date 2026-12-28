#!/usr/bin/env python3
"""Void Bag pickup-overflow cases on vanilla 1.4.5.8 (see voidlib.py for the frame order and fixture).
One host session per case (fresh world load, fresh Classic player 1).  usage: cases.py [name-prefix ...]
-> work/case_<name>.json, work/cases_summary.json"""
import sys, json, os
from concurrent.futures import ProcessPoolExecutor
from voidlib import *

FILL = 3507            # Copper Shortsword x1 as filler (1.4.5.8 maxStack 9999, never the dropped type)
DIRT, GEL, WOOD, ARROW, MUSKET, COPPER, SILVER, GOLD, PLAT = 2, 23, 9, 40, 97, 71, 72, 73, 74
BATFISH, CRYSTAL, BUCKET, HEART, AXE = 2450, 3822, 205, 58, 3506
CONTACT = (PX + 2, PY + 26)            # 16x16 world item overlapping the player hitbox, resting on the floor (y 4720)
PULL = (PX + 20 + 22, PY + 26)         # inside the 42 px grab box, not touching
FAR = (PX + 20 + 80, PY + 26)


def full(bag=None, slot=0, empty=(), extra=None):
    inv = {k: (FILL, 1) for k in range(50) if k not in empty}
    if bag: inv[slot] = (bag, 1)
    if extra: inv.update(extra)
    return inv


def vfull(extra=None, empty=()):
    v = {k: (FILL, 1) for k in range(40) if k not in empty}
    if extra: v.update(extra)
    return v


def ev_setinv(slot, typ, n=1):
    def f(s, tag): s.setinv(slot, typ, n)
    f.desc = "inventory[%d] <- %d x%d" % (slot, typ, n); return f


def ev_spawn(typ, n, pos, slot=0):
    def f(s, tag): spawn_item(s, tag + ".spawn", typ, n, pos, slot=slot)
    f.desc = "spawn %d x%d at %s (Main.item[%d])" % (typ, n, pos, slot); return f


def ev_move(pos, slot=0):
    def f(s, tag): wi_reg(s, slot); regset(s, "position", "vec2", pos); wi_reg(s, slot); regset(s, "velocity", "vec2", (0.0, 0.0))
    f.desc = "Main.item[%d].position <- %s, velocity <- 0" % (slot, pos); return f


def ev_direct_pickup(slot=0):
    """Player.PickupItem(Main.item[slot]) called by the host between frames (no Update, so no fresh IsVoidVaultEnabled)"""
    def f(s, tag):
        snapshot(s, tag + ".dpre"); wi_reg(s, slot); s.callm2(tag + ".pick", "player", "PickupItem", [("reg", None)]); snapshot(s, tag + ".dpost")
    f.desc = "direct Player.PickupItem(Main.item[%d]) between frames" % slot; f.direct = True; return f


def ev_unique(slot=0):
    def f(s, tag): wi_reg(s, slot); s.callm2("_in", "reg", "get_inner", [], ret="reg"); regset(s, "uniqueStack", "bool", True)
    f.desc = "fixture: Main.item[%d].inner.uniqueStack <- true (no 1.4.5.8 item sets it)" % slot; return f


def ev_prefix(p, slot=0):
    def f(s, tag): wi_reg(s, slot); s.callm2(tag + ".prefix", "reg", "Prefix", [("i32", p)])
    f.desc = "WorldItem.Prefix(%d) on Main.item[%d]" % (p, slot); return f


C = []
def case(name, note, inv, vault=None, ticks=3, events=None, mouse=None, inv_open=False, reach="normal play", spawn=(GEL, 7, CONTACT), settle=1,
         more=()):
    """settle: frames run before the case's own frame 0 (so Update has latched IsVoidVaultEnabled once)"""
    ev = {k + settle: list(v) for k, v in (events or {}).items()}
    if spawn: ev.setdefault(settle, []).insert(0, ev_spawn(*spawn))
    for k, (typ, n, pos) in enumerate(more, 1): ev[settle].insert(k, ev_spawn(typ, n, pos, slot=k))
    C.append(dict(name=name, note=note, inv=inv, vault=vault or {}, ticks=ticks + settle, events=ev, mouse=mouse, inv_open=inv_open,
                  reach=reach, settle=settle, watch=tuple(range(1 + len(more)))))

# A: inventory only (no bag)
case("A01_inv_one_empty", "main inventory full except slot 30; dirt (useStyle 1) has no empty hotbar slot -> backward search finds 30",
     full(empty=(30,)), spawn=(DIRT, 7, CONTACT))
case("A02a_hotbar_first_dirt", "slots 4 and 30 empty; dirt has a useStyle -> first empty hotbar slot 4", full(empty=(4, 30)), spawn=(DIRT, 7, CONTACT))
case("A02b_backward_gel", "slots 4 and 30 empty; gel has no useStyle -> backward search from 49 finds 30", full(empty=(4, 30)))
case("A03_inv_partial_rest_on_ground", "slot 12 gel 9990, no bag: 9 fit, 11 stay on the ground", full(extra={12: (GEL, 9990)}), spawn=(GEL, 20, CONTACT))
case("A04_inv_full_no_bag", "inventory full, no bag: nothing moves", full())
# B: open Void Bag (4131) in slot 0, main inventory otherwise full
case("B10_vault_empty", "bag open, vault empty -> bank4[0]", full(OPEN_BAG))
case("B10f_first_frame", "same, item present on the very first frame of a new player: IsVoidVaultEnabled is false before that Update, "
     "IL_055e latches it before GrabItems (IL_6b2e), so the item still goes to bank4[0]", full(OPEN_BAG), settle=0)
case("B11_vault_match", "vault slot 5 gel 100 -> merged into slot 5", full(OPEN_BAG), {5: (GEL, 100)})
case("B12_vault_match_split", "vault 0-4 dirt, slot 5 gel 9990; drop gel 30 -> slot 5 to 9999, 21 to first empty slot 6",
     full(OPEN_BAG), {**{k: (DIRT, 10) for k in range(5)}, 5: (GEL, 9990)}, spawn=(GEL, 30, CONTACT))
case("B13_vault_full", "vault full of filler: item stays, ItemSpace false", full(OPEN_BAG), vfull())
case("B14_vault_full_match", "vault full, slot 17 gel 9000 -> merged", full(OPEN_BAG), vfull({17: (GEL, 9000)}))
case("B15_inv_partial_then_vault", "inventory slot 12 gel 9990; drop 30 -> 9 into slot 12, 21 into bank4[0]",
     full(OPEN_BAG, extra={12: (GEL, 9990)}), spawn=(GEL, 30, CONTACT))
case("B16_inv_empty_slot_wins", "bag open but slot 30 empty -> inventory slot 30, vault untouched", full(OPEN_BAG, empty=(30,)), {2: (GEL, 5)})
case("B17_vault_two_matching", "vault slots 3 and 8 gel 9995; drop 12 -> 4 + 4, remaining 4 to bank4[0]",
     full(OPEN_BAG), {3: (GEL, 9995), 8: (GEL, 9995)}, spawn=(GEL, 12, CONTACT))
case("B18_vault_partial_rest_on_ground", "vault full, slot 17 gel 9990; drop 30 -> 9 merged, 21 stay on the ground",
     full(OPEN_BAG), vfull({17: (GEL, 9990)}), spawn=(GEL, 30, CONTACT))
case("B19_vault_favorite_stack", "vault slot 5 favorited gel 100 (gel is not OnlyNeedOneInInventory) -> merged",
     full(OPEN_BAG), {5: (GEL, 100, True)})
# C: bag states
case("C20_closed_bag", "closed bag 5325 in slot 0: not a vault source", full(CLOSED_BAG))
case("C21_both_bags", "open bag slot 0 and closed bag slot 1: HasItem(4131) -> vault", full(OPEN_BAG, extra={1: (CLOSED_BAG, 1)}))
case("C22_bag_on_mouse", "inventory open, open bag on Main.mouseItem, slots full of filler: no vault",
     full(), mouse=(OPEN_BAG, 1), inv_open=True)
case("C23_mouse_gel_bag_in_inv", "inventory open, mouse holds gel 10, bag in slot 0: drop goes to the vault, mouse unchanged",
     full(OPEN_BAG), mouse=(GEL, 10), inv_open=True)
case("C24_mouse_gel_no_bag", "inventory open, mouse holds gel 10, no bag: drop stays (GetItem never fills the mouse)",
     full(), mouse=(GEL, 10), inv_open=True)
case("C25_toggle_frames", "open bag: gel A to vault at t1; before t4 bag -> closed (ChangeItemType result) and gel B spawns, stays; "
     "before t7 bag -> open, B goes to the vault on that frame", full(OPEN_BAG), ticks=9,
     events={3: [ev_setinv(0, CLOSED_BAG), ev_spawn(GEL, 5, CONTACT)], 6: [ev_setinv(0, OPEN_BAG)]})
case("C26_stale_latch_true", "open bag for 2 frames (latch true), bag -> closed, direct PickupItem without Update -> still vault "
     "(IsVoidVaultEnabled stale true, useVoidBag false); next Update clears the latch", full(OPEN_BAG), ticks=4, spawn=None,
     events={2: [ev_setinv(0, CLOSED_BAG), ev_spawn(GEL, 7, CONTACT), ev_direct_pickup()]}, reach="host call between frames")
case("C27_stale_latch_false", "closed bag for 2 frames (latch false), bag -> open, direct PickupItem -> stays (latch false, "
     "useVoidBag true); the next Update latches true and the item goes to the vault", full(CLOSED_BAG), ticks=4, spawn=None,
     events={2: [ev_setinv(0, OPEN_BAG), ev_spawn(GEL, 7, CONTACT), ev_direct_pickup()]}, reach="host call between frames")
# D: pickup restrictions
case("D30_coin_to_vault", "slots 0-53 full (coin slots platinum 9999), bag: copper coin x5 -> bank4[0]",
     full(OPEN_BAG, extra={k: (PLAT, 9999) for k in range(50, 54)}), spawn=(COPPER, 5, CONTACT))
case("D31_coin_docoins_index", "fixture inventory[0] copper 100; vault empty; copper x3 -> bank4[0], then "
     "GetItem_FillEmptyInventorySlot_VoidBag calls DoCoins(0) on inventory[0] (not bank4[0])",
     full(OPEN_BAG, 1, extra={0: (COPPER, 100), **{k: (PLAT, 9999) for k in range(50, 54)}}), spawn=(COPPER, 3, CONTACT),
     reach="fixture (a 100-copper inventory stack is normally converted at once)")
case("D32_gel_ammo_then_vault", "ammo slot 54 gel 9990, bag: FillAmmo +9, the other 11 -> bank4[0]",
     full(OPEN_BAG, extra={54: (GEL, 9990)}), spawn=(GEL, 20, CONTACT))
case("D33_arrow_empty_ammo_slot", "ammo slots empty, bag: wooden arrows fill empty ammo slot 54 (CanFillEmptyAmmoSlot)",
     full(OPEN_BAG), spawn=(ARROW, 10, CONTACT))
case("D34_arrow_ammo_full", "ammo slots full of musket balls 9999, bag: arrows -> bank4[0]",
     full(OPEN_BAG, extra={k: (MUSKET, 9999) for k in range(54, 58)}), spawn=(ARROW, 10, CONTACT))
case("D35_gel_skips_empty_ammo", "ammo slots empty, bag: gel never opens an empty ammo slot -> bank4[0]", full(OPEN_BAG))
case("D36_quest_fish_rejected", "Batfish (questItem) with full inventory and open bag: CanVoidVaultAccept false, stays",
     full(OPEN_BAG), spawn=(BATFISH, 1, CONTACT))
case("D37_quest_fish_inventory", "Batfish with slot 30 empty -> inventory", full(OPEN_BAG, empty=(30,)), spawn=(BATFISH, 1, CONTACT))
case("D38_defender_crystal_rejected", "item 3822 (DD2 energy crystal) rejected by CanVoidVaultAccept", full(OPEN_BAG), spawn=(CRYSTAL, 3, CONTACT))
case("D39_unique_stack_fixture", "fixture uniqueStack on the dropped gel, inventory already has gel in slot 12, slot 30 empty: "
     "GetItem returns at IL_0024, ItemSpace (false,false)", full(OPEN_BAG, empty=(30,), extra={12: (GEL, 5)}),
     events={0: [ev_unique()]}, reach="fixture (no 1.4.5.8 item has uniqueStack)")
case("D41_bucket_fav_inventory", "inventory slot 12 favorited Empty Bucket 5: bucket is not OnlyNeedOneInInventory (override set), so it merges",
     full(OPEN_BAG, extra={12: (BUCKET, 5, True)}), spawn=(BUCKET, 1, CONTACT))
case("D45_axe_fav_vault", "vault full except slot 9 = favorited Copper Axe x5 (OnlyNeedOneInInventory): axe at grab distance -> "
     "ItemSpaceForCofveve false (CanItemSlotAcceptPickup), no pull for 4 frames; moved into contact -> GetItem_VoidVault checks "
     "CanStack only and merges into the favorited slot", full(OPEN_BAG), vfull({9: (AXE, 5, True)}), ticks=7, spawn=(AXE, 1, PULL),
     events={4: [ev_move(CONTACT)]})
case("D46_axe_fav_inventory", "inventory slot 12 favorited Copper Axe x5: GetItem_FillIntoOccupiedSlot refuses it "
     "(CanItemSlotAcceptPickup), axe -> bank4[0]", full(OPEN_BAG, extra={12: (AXE, 5, True)}), spawn=(AXE, 1, CONTACT))
case("D47_axe_fav_inventory_no_bag", "same without bag: stays on the ground", full(extra={12: (AXE, 5, True)}), spawn=(AXE, 1, CONTACT))
case("D48_axe_fav_vault_and_free_slot", "vault: slot 9 favorited axe x5, rest empty; axe in contact -> occupied pass first, "
     "merges into favorited slot 9 instead of empty slot 0", full(OPEN_BAG), {9: (AXE, 5, True)}, spawn=(AXE, 1, CONTACT))
# D43 (heart, Sets.IsAPickup) is not run: PickupItem -> Heal -> HealEffect -> CombatText.NewText needs client fonts in this host.
case("D44_prefix_mismatch", "vault slot 3 copper axe prefix 0; dropped copper axe gets prefix via WorldItem.Prefix(1) -> CanStack false, bank4[0]",
     full(OPEN_BAG), {3: (AXE, 1)}, spawn=(AXE, 1, CONTACT), events={0: [ev_prefix(1)]})
# F: several world items in one GrabItems pass (index order 0..399) and bag placement fixtures
case("F60_two_items_last_vault_slot", "vault full except slot 39; gel (Main.item[0]) and dirt (Main.item[1]) touch the player on the same "
     "frame -> gel takes slot 39, dirt stays", full(OPEN_BAG), vfull(empty=(39,)), more=[(DIRT, 4, CONTACT)])
case("F61_two_gel_stacks_merge", "vault empty; two gel stacks 7 and 5 touch on the same frame -> slot 0 = 7, then 5 merge into it",
     full(OPEN_BAG), more=[(GEL, 5, CONTACT)])
case("F62_two_pulled_one_slot", "vault full except slot 39; gel and dirt both at grab distance -> both ItemSpace true and both pulled to "
     "the vault; the first to touch takes slot 39, the other then fails ItemSpace and is released",
     full(OPEN_BAG), vfull(empty=(39,)), ticks=12, spawn=(GEL, 7, PULL), more=[(DIRT, 4, (PULL[0] + 6, PULL[1]))])
case("F63_bag_in_ammo_slot", "fixture: open bag in ammo slot 55 (HasItem scans 0-57) -> vault enabled",
     full(extra={55: (OPEN_BAG, 1)}), reach="fixture (the ammo slot UI only takes ammo)")
case("F64_bag_stack_of_two", "two open bags stacked in slot 0 (maxStack 9999 in 1.4.5.8) -> vault enabled",
     full(extra={0: (OPEN_BAG, 2)}))
case("F65_bag_in_coin_slot_with_coin", "fixture: open bag in coin slot 50 and copper coins dropped with slots 0-49, 51-53 full -> "
     "copper to bank4[0]", full(extra={50: (OPEN_BAG, 1), **{k: (PLAT, 9999) for k in range(51, 54)}}), spawn=(COPPER, 3, CONTACT),
     reach="fixture (the coin slot UI only takes coins)")
# E: pull motion (GrabItems -> PullItem_ToVoidVault = PullItem_Pickup(12, 5) vs PullItem_Common(0.75))
case("E50_pull_to_vault", "grab distance, inventory full, bag: PullItem_ToVoidVault every frame until contact", full(OPEN_BAG), ticks=16, spawn=(GEL, 7, PULL))
case("E51_pull_common", "grab distance, slot 30 empty, no bag: PullItem_Common", full(empty=(30,)), ticks=16, spawn=(GEL, 7, PULL))
case("E52_pull_vault_full", "grab distance, vault full: no pull", full(OPEN_BAG), vfull(), ticks=6, spawn=(GEL, 7, PULL))
case("E53_pull_toggle_midflight", "pull to vault, bag closed before t4: pull stops", full(OPEN_BAG), ticks=12, spawn=(GEL, 7, PULL),
     events={3: [ev_setinv(0, CLOSED_BAG)]})
case("E54_pull_inventory_partial_then_vault", "grab distance, inventory slot 12 gel 9990, bag, vault empty: ItemSpace takes the "
     "inventory branch (common pull); on contact 9 go to slot 12 and the rest to bank4[0]",
     full(OPEN_BAG, extra={12: (GEL, 9990)}), ticks=16, spawn=(GEL, 30, PULL))
case("E55_far_no_pull", "outside the grab box: nothing", full(OPEN_BAG), ticks=3, spawn=(GEL, 7, FAR))


def build(c):
    s = new_session()
    reset(s, c["inv"], c["vault"], c["mouse"], inventory_open=c["inv_open"])
    log = []
    for t in range(c["ticks"]):
        for f in c["events"].get(t, []):
            f(s, "t%d" % t); log.append((t, f.desc, getattr(f, "direct", False)))
        tick(s, "t%d" % t, watch=c["watch"])
    return s, log


def run_case(name):
    c = next(x for x in C if x["name"] == name)
    s, log = build(c)
    r, _ = run_session("case_" + c["name"], s)
    ticks = []
    for t in range(c["ticks"]):
        o = {"t": t + 1}
        evs = [d for (tt, d, _) in log if tt == t]
        if evs: o["events_before"] = evs
        if any(dr for (tt, _, dr) in log if tt == t):
            o["direct_pickup"] = {"pre": parse_snapshot(r, "t%d.dpre" % t), "post": parse_snapshot(r, "t%d.dpost" % t)}
        o["watched_world_items"] = list(c["watch"])
        if "t%d.spawn" % t in r: o["spawned_slot"] = r["t%d.spawn" % t]["ret"]
        o.update(parse_tick(r, "t%d" % t, watch=c["watch"]))
        ticks.append(o)
    out = dict(format="lean4terria-void-overflow-v1", case=c["name"], note=c["note"], reachability=c["reach"], settle_frames=c["settle"],
               source="Terraria 1.4.5.8 TerrariaServer.exe (read-only Steam install) in a private Mono host",
               world="work/seed42_tree.wld (copy of seed42_small.wld, sha256 910d73d8...75652)",
               frame_order=__import__("voidlib").__doc__,
               setup=dict(inventory={k: list(v) for k, v in sorted(c["inv"].items())}, bank4={k: list(v) for k, v in sorted(c["vault"].items())},
                          mouseItem=c["mouse"], playerInventory_open=c["inv_open"], player_position=[PX, PY]),
               ticks=ticks)
    json.dump(out, open("work/case_%s.json" % c["name"], "w"), indent=0)
    return c["name"], summarize(out)


def safe_case(name):
    try: return run_case(name)
    except BaseException as e: return name, [{"error": str(e)[:2000]}]


def diff_store(a, b):
    da = {x[0]: x[1:] for x in a}; db = {x[0]: x[1:] for x in b}
    return {k: [da.get(k), db.get(k)] for k in sorted(set(da) | set(db)) if da.get(k) != db.get(k)}


def summarize(o):
    lines = []
    for t in o["ticks"]:
        for col in (["direct_pickup"] if "direct_pickup" in t else []) + ["tick"]:
            pre, post = (t["direct_pickup"]["pre"], t["direct_pickup"]["post"]) if col == "direct_pickup" else (t["pre"], t["post"])
            w = pre.get("w0", {})
            d = dict(t=t["t"], col=col, vv_pre=pre["IsVoidVaultEnabled"], uvb_pre=pre["useVoidBag"], vv_post=post["IsVoidVaultEnabled"],
                     itemspace_pre=[w.get("ItemSpace", {}).get("CanTakeItem"), w.get("ItemSpace", {}).get("ItemIsGoingToVoidVault")] if pre["world_items"] else None,
                     inv=diff_store(pre["inventory"], post["inventory"]), vault=diff_store(pre["bank4"], post["bank4"]),
                     mouse=[pre["mouseItem"], post["mouseItem"]] if pre["mouseItem"] != post["mouseItem"] else None,
                     ground=[pre["world_items"], post["world_items"]],
                     grabbed=post.get("w0", {}).get("beingGrabbed") if post["world_items"] else None,
                     vel_post=post.get("w0", {}).get("velocity_bits") if post["world_items"] else None)
            if t.get("events_before") and col == "tick": d["events"] = t["events_before"]
            lines.append({k: v for k, v in d.items() if v not in (None, {}, [])})
    return lines


if __name__ == "__main__":
    want = sys.argv[1:]
    todo = [c for c in C if not want or any(c["name"].startswith(w) for w in want)]
    summ = {}
    if os.path.exists("work/cases_summary.json") and want: summ = json.load(open("work/cases_summary.json"))
    with ProcessPoolExecutor(int(os.environ.get("JOBS", "6"))) as ex:
        for name, lines in ex.map(safe_case, [c["name"] for c in todo]):
            summ[name] = lines; print(name, "FAILED" if lines and "error" in lines[0] else "ok")
    json.dump(dict(sorted(summ.items())), open("work/cases_summary.json", "w"), indent=1)
