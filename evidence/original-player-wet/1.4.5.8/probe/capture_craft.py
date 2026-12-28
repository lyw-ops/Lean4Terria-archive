#!/usr/bin/env python3
"""Milestone 1b: crafting visibility of the Void Bag portal (Recipe.CollectItemsFromChests -> Recipe._recipeChests, op 79).
Native session as capture_voidlens (use the open bag, 40 drift frames), then one direct call per frame from the
Players-stage hook (after Player.Update, before UpdateProjectiles: the portal is where the previous frame left it).
Fixtures per frame: inventory writes (Player.inventory[k] via SETINV) and a one-frame player.position write
(restored in the same hook) that puts the portal's hitbox closest point on the +-39 tile edge of
NearbyChests.GetBanksInRangeOf (Rectangle(cx-39, cy-39, 79, 79).Contains).
pass 1 reads the portal hitbox, pass 2 runs the boundary fixtures.  -> ../traces/vl_craft_visibility.json
usage: capture_craft.py [trough]   (trough: Money Trough 525 instead of the Void Bag portal -> ../traces/mt_craft_visibility*.json)"""
import sys, json
from capture import *
from dungeon import recipe_chests
TROUGH = len(sys.argv) > 1 and sys.argv[1] == "trough"
M = ("px", 33000, 4715) if TROUGH else ("px", 33000, 4650)
ITEM = 3213 if TROUGH else 4131; PFX = "mt" if TROUGH else "vl"
BASE = [("settle", (), M, 5), ("use", {"MouseLeft"}, M, 1), ("drift", (), M, 75 if TROUGH else 40)]

def rc(name, pre=None, teleport=None):
    def h(s, p):
        if pre: pre(s)
        if teleport:
            s.getf(p + name + ".pos0", "player", "position", "vec2")
            s.setf("player", "position", "vec2", teleport)
        s.getf(p + name + ".pos", "player", "position", "vec2")
        recipe_chests(s, p + name + ".rc")
        if teleport: s.setf("player", "position", "vec2", REST)
    return h
def inv(*sets):
    def f(s):
        for k, t, n in sets: s.setinv(k, t, n)
    return f

out1 = run(PFX + "_craft_pass1", [(0, ITEM, 1)], BASE + [("idle", (), M, 1)], slots=(0,), doc="pass 1: portal position")
fr = out1["frames"][-1]; P = fr["projectiles"]["0"]; REST = tuple(fr["player"]["position"])
L, T = int(P["position"][0]), int(P["position"][1]); W, H = P["width"], P["height"]
print("portal hitbox", L, T, W, H, "player", REST)
def tp(cx, cy): return (float(cx * 16 + 8 - 10), float(cy * 16 + 8 - 21))     # centre at the middle of tile (cx, cy)
cy0 = int((REST[1] + 21) // 16)
right_in, right_out = (L // 16 - 39, cy0), (L // 16 - 40, cy0)                  # portal right of the player: closest x = Left
left_in, left_out = ((L + W) // 16 + 39, cy0), ((L + W) // 16 + 40, cy0)        # portal left: closest x = (float)Right
cxm = (L + W // 2) // 16
up_in, up_out = (cxm, (T + H) // 16 + 39), (cxm, (T + H) // 16 + 40)            # portal above: closest y = (float)Bottom
STEPS = [
 ("trough_no_bag", inv((0, 0, 0)), None), ("trough_closed_bag", inv((0, 5325, 1)), None), ("trough_open_bag", inv((0, 4131, 1)), None),
 ("trough_edge_right_in", inv((0, 0, 0)), tp(*right_in)), ("trough_edge_right_out", None, tp(*right_out)),
 ("trough_edge_up_in", None, tp(*up_in)), ("trough_edge_up_out", None, tp(*up_out)),
] if TROUGH else [
 ("open_bag", None, None),
 ("no_bag", inv((0, 0, 0)), None),
 ("closed_bag_slot0", inv((0, 5325, 1)), None),
 ("closed_bag_slot57", inv((0, 0, 0), (57, 5325, 1)), None),
 ("closed_bag_stack0_slot0", inv((57, 0, 0), (0, 5325, 0)), None),
 ("closed_and_open_bag", inv((0, 4131, 1), (1, 5325, 1)), None),
 ("no_bag_again", inv((0, 0, 0), (1, 0, 0)), None),
 ("edge_right_in", None, tp(*right_in)), ("edge_right_out", None, tp(*right_out)),
 ("edge_left_in", None, tp(*left_in)), ("edge_left_out", None, tp(*left_out)),
 ("edge_up_in", None, tp(*up_in)), ("edge_up_out", None, tp(*up_out)),
 ("open_bag_far", inv((0, 4131, 1)), tp(*right_out)),
]
script = BASE + [("rc_" + n, (), M, 1, rc(n, pre, t)) for n, pre, t in STEPS]
out = run(PFX + "_craft_visibility", [(0, ITEM, 1)], script, slots=(0,), doc=__doc__)
summary = dict(portal_hitbox=[L, T, W, H], player_rest=list(REST), steps={})
for k, fr in enumerate(out["frames"]):
    if not fr["phase"].startswith("rc_"): continue
    n = fr["phase"][3:]; d = fr["direct_calls"]
    portal = out["frames"][k - 1]["projectiles"]["0"]["position"]      # where the previous frame's UpdateProjectiles left it
    pos = d[n + ".pos"]
    c = [pos[0] + 10, pos[1] + 21]
    summary["steps"][n] = dict(player_position=list(pos), center_tile=[int(c[0] // 16), int(c[1] // 16)], inventory_before_fixture=fr["inventory"],
                               recipe_chests=d[n + ".rc"], portal_position_before_call=portal,
                               inventory_note="inventory is the Players-stage snapshot taken before this frame's fixture")
    print("%-24s centre tile %s  rc=%s" % (n, summary["steps"][n]["center_tile"], d[n + ".rc"]))
json.dump(summary, open(os.path.join(TR, PFX + "_craft_visibility_summary.json"), "w"), indent=1)
