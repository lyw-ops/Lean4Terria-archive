#!/usr/bin/env python3
"""Dev scenarios for the manual drop (Q / Throw, cursor item) on vanilla 1.4.5.8. One host run per scenario.
usage: scenarios.py [name ...]   -> ../results/dev/<name>.json"""
import json, os, sys, random
from throwlib import *

CX, CY = 2055 * 16 + 10, 296 * 16 - 42 + 21          # player Center at the stand point (32890, 4715)
I = {"inventory": True}
T = {"keys": ["throw"]}
TI = {"keys": ["throw"], "inventory": True}
RC = {"inventory": True, "mouseRight": True, "mouseRightRelease": True}
FULL = [[k, 2, 9999] for k in range(50)]                # 50 main slots of max-stack dirt: GetItem has no room for stone
BOX = [(x, y) for x in range(2054, 2058) for y in range(293, 297)]

def far(k, n=400):
    """filler positions 600..1100 px from the player (no grab / pull), on screen"""
    return CX + 600 + (k * 37) % 500, CY - 300 + (k * 53) % 600

def filler(n=400, typ=2, stack=9999, age=lambda k: 10 + k):
    return [[*far(k), typ, stack, age(k)] for k in range(n)]

def put(world, k, x, y, typ, stack, age, pre=0):
    world[k] = [x, y, typ, stack, age, pre]
    return world

S = {}
def sc(name, **kw): S[name] = dict(name=name, **kw)

# --- hotbar / Throw key ---------------------------------------------------------------------------------------------------
sc("hotbar_whole", inv=[[0, 2, 37]], frames=[{}, T, {}, {}, {}], track=[0, 1])
sc("hotbar_other_slot", inv=[[0, 2, 37], [4, 3, 15]], frames=[{"keys": ["Hotbar5"]}, {}, T, {}, {}], track=[0, 1])
sc("hotbar_switch_same_frame", inv=[[0, 2, 5], [2, 3, 6]], frames=[{"keys": ["Hotbar3", "throw"]}, {}, {}], track=[0, 1])
sc("favorite_blocked", inv=[[0, 2, 37, 0, 1]], frames=[T, {}, T, {}], track=[0])
sc("hold_then_switch", inv=[[0, 2, 10], [1, 3, 10], [2, 61, 10]],
   frames=[T] * 13 + [{"keys": ["throw", "Hotbar2"]}] + [T] * 11 + [{}, T, {}, {}], track=[0, 1, 2])
sc("repress_during_animation", inv=[[0, 2, 10], [1, 3, 10]],
   frames=[T, {}, {"keys": ["Hotbar2"]}, T, {}, {}, {}, {}, {}, {}, {}, T, {}, {}], track=[0, 1, 2])
sc("walking_right", inv=[[0, 2, 10]], frames=[{"keys": ["right"]}] * 8 + [{"keys": ["right", "throw"]}, {}, {}], track=[0])
sc("walking_left", inv=[[0, 2, 10]], frames=[{"keys": ["left"]}] * 8 + [{"keys": ["left", "throw"]}, {}, {}], track=[0])
sc("prefixed_weapon", inv=[[0, 4, 1, 81]], frames=[T, {}], track=[0])
sc("voodoo_doll", inv=[[0, 267, 1]], frames=[T, {}, {}], track=[0])
sc("overflow_offset_wood", inv=[[0, 9, 3]], frames=[T, {}], track=[0])
sc("pickup_delay", inv=[[0, 2, 37]], frames=[T] + [{}] * 110, track=[0])
sc("pickup_delay_walk_over", inv=[[0, 2, 37]], frames=[T] + [{"keys": ["right"]}] * 22 + [{}] * 90, track=[0])
sc("pickup_delay_voodoo_walk_over", inv=[[0, 267, 1]], frames=[T] + [{"keys": ["right"]}] * 22 + [{}] * 90, track=[0])
sc("chat_blocks_throw", inv=[[0, 2, 10]], frames=[dict(T, chat=True), {"chat": True}, {}, T, {}], track=[0, 1])
sc("selected_empty", inv=[[1, 2, 10]], frames=[T, {}], track=[0])
# --- cursor item --------------------------------------------------------------------------------------------------------
sc("cursor_right_click", mouse=[2, 20], frames=[RC, dict(I, mouseRight=True, mouseRightRelease=False), I, {}], track=[0, 1])
sc("cursor_right_click_over_ui", mouse=[2, 20], frames=[dict(RC, mouseInterface=True), I], track=[0])
sc("cursor_right_click_with_hotbar", mouse=[3, 7], inv=[[0, 2, 10]], frames=[RC, I], track=[0, 1])
sc("cursor_throw", mouse=[3, 7], inv=[[0, 2, 10]], frames=[TI, I, I], track=[0, 1])
sc("cursor_throw_selected_empty", mouse=[3, 7], inv=[[1, 2, 10]], frames=[TI, I], track=[0, 1])
sc("cursor_favorite_throw", mouse=[3, 7, 0, 1], inv=[[0, 2, 10]], frames=[TI, I], track=[0, 1])
sc("cursor_favorite_full", mouse=[3, 7, 0, 1], inv=FULL, frames=[TI, I], track=[0, 1])
sc("cursor_prefixed_right_click", mouse=[4, 1, 81], frames=[RC, I], track=[0])
sc("close_inventory_cursor", mouse=[3, 7], inv=[[0, 2, 10]], frames=[{}], track=[0])
sc("close_inventory_full", mouse=[3, 7], inv=FULL, frames=[{"seed": 1234}, {}], track=[0])
sc("close_inventory_full_seed2", mouse=[3, 7], inv=FULL, frames=[{"seed": 99}, {}], track=[0])
sc("close_inventory_full_direct", mouse=[3, 7], inv=FULL, frames=[{"seed": 1234, "direct": True}, {}], track=[0])
sc("close_inventory_full_direct2", mouse=[3, 7], inv=FULL, frames=[{"seed": 99, "direct": True}, {}], track=[0])
sc("chat_cursor_right_click", mouse=[2, 5], frames=[dict(RC, chat=True), I], track=[0])
sc("nothrow_right_click", mouse=[2, 5], noThrow=3, frames=[RC, RC, RC, RC, I], track=[0])
sc("nothrow_throw_key", mouse=[2, 5], inv=[[0, 3, 4]], noThrow=5, frames=[TI, I], track=[0])
sc("nothrow_closed", inv=[[0, 3, 4]], noThrow=5, frames=[{}, T], track=[0])
# --- liquids at the spawn box ---------------------------------------------------------------------------------------------
for kind, nm in ((0, "water"), (1, "lava"), (2, "honey"), (3, "shimmer")):
    sc("liquid_" + nm, inv=[[0, 2, 10]], liquids=[[x, y, 255, kind] for x, y in BOX], frames=[T, {}], track=[0])
sc("liquid_water_shallow", inv=[[0, 2, 10]], liquids=[[x, 295, 40, 0] for x in range(2054, 2058)], frames=[T, {}], track=[0])
sc("liquid_water_above", inv=[[0, 2, 10]], liquids=[[x, 293, 255, 0] for x in range(2054, 2058)], frames=[T, {}], track=[0])
# --- full world (Main.item[0..399]) ---------------------------------------------------------------------------------------
sc("world_free_slot", inv=[[0, 2, 37]], world=filler(), air=[137, 250], frames=[T], track=[137])
w = filler()
for k, age, typ in ((50, 1300, 58), (120, 1500, 58), (300, 1201, 58), (200, 1200, 58), (310, 1499, 184)):
    put(w, k, *far(k), typ, 1, age)
sc("world_pickup_replace", inv=[[0, 2, 37]], world=w, frames=[T], track=[120])
w = filler()
for k in (50, 60): put(w, k, *far(k), 58, 1, 1500)
sc("world_pickup_tie", inv=[[0, 2, 37]], world=w, frames=[T], track=[50, 60])
w = filler(age=lambda k: 1000 + k % 7)
for k in (10, 20): put(w, k, *far(k), 2, 9999, 99999)
put(w, 30, *far(30), 58, 1, 1100)
sc("world_oldest", inv=[[0, 2, 37]], world=w, frames=[T], track=[10, 20])
sc("world_all_age0", inv=[[0, 2, 37]], world=filler(age=lambda k: 0), frames=[T], track=[0, 400])
w = filler()
put(w, 5, CX + 700, CY, 2, 10, 100); put(w, 9, CX + 900, CY + 40, 2, 20, 50); put(w, 30, CX + 1300, CY, 2, 5, 10)
sc("world_stack_basic", inv=[[0, 3, 37]], world=w, frames=[T], track=[5, 9, 30])
w = filler()
for k, typ, n, age, dx in ((3, 71, 60, 500, 600), (7, 71, 50, 400, 700), (11, 71, 30, 300, 800), (15, 72, 99, 10, 900), (16, 72, 1, 5, 950),
                          (20, 73, 99, 70, 1000), (21, 73, 1, 80, 1010), (25, 74, 3, 9, 640)):
    put(w, k, CX + dx, CY - 100, typ, n, age)
sc("world_coins", inv=[[0, 2, 37]], world=w, frames=[T], track=[3, 7, 11, 15, 16, 20, 21])
w = filler()
for k, dx, n, age in ((40, 620, 3, 5), (41, 1250, 2, 9), (42, 1900, 7, 3), (43, -1500, 1, 7), (44, 700, 4, 5)):
    put(w, k, CX + dx, CY, 75, n, age)
put(w, 45, CX + 650, CY, 2, 3, 2); put(w, 46, CX + 660, CY, 2, 4, 1)
sc("world_stars_vs_dirt", inv=[[0, 3, 37]], world=w, frames=[T], track=[40, 41, 42, 43, 44, 45, 46])
w = filler(age=lambda k: 5)
put(w, 70, CX - 1200, CY, 2, 3, 5); put(w, 71, CX + 1300, CY, 2, 4, 5)
sc("world_too_far", inv=[[0, 3, 37]], world=w, frames=[T], track=[70, 71])
w = filler()
put(w, 80, CX + 700, CY, 4, 1, 50, 81); put(w, 81, CX + 710, CY, 4, 1, 60, 82); put(w, 82, CX + 720, CY, 4, 1, 70, 81)
sc("world_prefix_canstack", inv=[[0, 3, 37]], world=w, frames=[T], track=[80, 81, 82])
rnd = random.Random(7)
w = filler()
for k in rnd.sample(range(400), 60):
    put(w, k, CX + rnd.randint(-1500, 1500), CY + rnd.randint(-900, 900), rnd.choice([2, 3, 75, 71]), rnd.randint(1, 60), rnd.randint(0, 3000))
sc("world_many_transfers", inv=[[0, 9, 37]], world=w, frames=[T], track=[0])

if __name__ == "__main__":
    out = os.path.join(HERE, "..", "results", "dev"); os.makedirs(out, exist_ok=True)
    names = sys.argv[1:] or list(S)
    for n in names:
        o = run_scenario(S[n])
        json.dump(o, open(os.path.join(out, n + ".json"), "w"))
        f = o["frames"]
        drops = [(k + 1, [(i["slot"], i["type"], i["stack"], i["prefix"]) for i in fr["afterPlayer"] if i["active"]]) for k, fr in enumerate(f)]
        first = next(((k, d) for k, d in drops if d), None)
        print("%-32s inv %s mouse %s anim %s first-active %s" % (n, f[-1]["inventory"][:4], f[-1]["mouse"],
              [fr["player"]["itemAnimation"] for fr in f][:6], first))
