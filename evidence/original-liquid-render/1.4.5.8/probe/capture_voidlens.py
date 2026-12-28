#!/usr/bin/env python3
"""Milestone 1: Void Bag portal (item 4131 open / 5325 closed -> projectile 734, aiStyle 154). -> ../traces/vl_*.json"""
import sys
from capture import *
M = ("px", 33000, 4650)          # aim: right and up of the player's centre (32890, 4715)
PORTAL = ("px", 32938, 4687)     # inside the portal hitbox once it has drifted (~frame 40)
def fix(**kw):
    def h(s, p):
        if "disable" in kw: s.setf("player", "disableVoidBag", "i32", kw["disable"])
        if "timeLeft" in kw: proj_reg(s, 0); regsetf(s, "timeLeft", "i32", kw["timeLeft"])
        if "clear" in kw: s.setinv(kw["clear"], 0, 0)
    return h
SC = {
 "vl_open_close_walk": dict(items=[(0, 4131, 1)], interact=[(0, "VoidLens")], doc="open bag: use, drift, right-click open, right-click close, reopen, walk left until it closes",
    script=[("settle", (), M, 5), ("use", {"MouseLeft"}, M, 1), ("drift", (), M, 40), ("hover", (), PORTAL, 1), ("rclick_open", {"MouseRight"}, PORTAL, 1),
            ("open", (), PORTAL, 5), ("rclick_close", {"MouseRight"}, PORTAL, 1), ("closed", (), PORTAL, 5), ("rclick_reopen", {"MouseRight"}, PORTAL, 1),
            ("open", (), PORTAL, 3), ("walk_left", {"Left"}, PORTAL, 45), ("stop", (), PORTAL, 10)]),
 "vl_closed_bag": dict(items=[(0, 5325, 1)], interact=[(0, "VoidLens")], doc="closed Void Bag 5325: same portal, opens bank4",
    script=[("settle", (), M, 5), ("use", {"MouseLeft"}, M, 1), ("drift", (), M, 40), ("hover", (), PORTAL, 1), ("rclick_open", {"MouseRight"}, PORTAL, 1), ("open", (), PORTAL, 5)]),
 "vl_hold_right": dict(items=[(0, 4131, 1)], interact=[(0, "VoidLens")], doc="right button held 6 frames: one toggle per press (mouseRightRelease)",
    script=[("settle", (), M, 5), ("use", {"MouseLeft"}, M, 1), ("drift", (), M, 40), ("hover", (), PORTAL, 1), ("hold_right", {"MouseRight"}, PORTAL, 6), ("release", (), PORTAL, 3)]),
 "vl_aim_left_down": dict(items=[(0, 4131, 1)], interact=[], doc="aim left/down (32700,4800)",
    script=[("settle", (), M, 5), ("use", {"MouseLeft"}, ("px", 32700, 4800), 1), ("drift", (), ("px", 32700, 4800), 40)]),
 "vl_aim_center": dict(items=[(0, 4131, 1)], interact=[], doc="mouse exactly on the shoot origin (32890,4715): dx = dy = 0 -> (direction, 0) * shootSpeed",
    script=[("settle", (), M, 5), ("use", {"MouseLeft"}, ("px", 32890, 4715), 1), ("drift", (), ("px", 32890, 4715), 30)]),
 "vl_hold_use": dict(items=[(0, 4131, 1)], interact=[], doc="left button held 70 frames: autoReuse false, one swing per press",
    script=[("settle", (), M, 5), ("hold_use", {"MouseLeft"}, M, 70), ("release", (), M, 5)]),
 "vl_replace": dict(items=[(0, 4131, 1)], interact=[], doc="second use 40 frames later: the older portal is killed",
    script=[("settle", (), M, 5), ("use", {"MouseLeft"}, M, 1), ("drift", (), M, 40), ("use2", {"MouseLeft"}, ("px", 32800, 4600), 1), ("drift", (), ("px", 32800, 4600), 20)]),
 "vl_disabled": dict(items=[(0, 4131, 1)], interact=[(0, "VoidLens")], doc="player.disableVoidBag = 0 (fixture) on the right-click frame: not opened",
    script=[("settle", (), M, 5), ("use", {"MouseLeft"}, M, 1), ("drift", (), M, 40), ("hover", (), PORTAL, 1), ("rclick", {"MouseRight"}, PORTAL, 1, fix(disable=0)), ("after", (), PORTAL, 3)]),
 "vl_expire_while_open": dict(items=[(0, 4131, 1)], interact=[(0, "VoidLens")], doc="opened, then projectile.timeLeft = 3 (fixture): portal dies, vault closes",
    script=[("settle", (), M, 5), ("use", {"MouseLeft"}, M, 1), ("drift", (), M, 40), ("hover", (), PORTAL, 1), ("rclick_open", {"MouseRight"}, PORTAL, 1),
            ("open", (), PORTAL, 2), ("set_timeleft", (), PORTAL, 1, fix(timeLeft=3)), ("open", (), PORTAL, 8)]),
 "vl_replace_while_open": dict(items=[(0, 4131, 1)], interact=[(0, "VoidLens"), (1, "VoidLens")],
    doc="portal opened by right-click, then the bag is used again: the new portal kills the tracked one, voidLensChest no longer resolves, the vault closes",
    script=[("settle", (), M, 5), ("use", {"MouseLeft"}, M, 1), ("drift", (), M, 40), ("hover", (), PORTAL, 1), ("rclick_open", {"MouseRight"}, PORTAL, 1),
            ("open", (), PORTAL, 3), ("use2", {"MouseLeft"}, ("px", 32800, 4600), 1), ("after", (), ("px", 32800, 4600), 5)]),
 "vl_vault_tile_same_storage": dict(items=[(0, 4131, 1), (1, 4076, 1)], interact=[(0, "VoidLens")],
    doc="Void Vault tile placed at (2060,295) and opened by right-click (chest -5); right-click the portal closes it; right-click portal opens; right-click the tile closes",
    script=[("settle", (), M, 5), ("select_vault", {"Hotbar2"}, M, 1), ("idle", (), M, 3), ("place_vault", {"MouseLeft"}, (2060, 295), 15),
            ("select_bag", {"Hotbar1"}, M, 1), ("idle", (), M, 3), ("use", {"MouseLeft"}, M, 1), ("drift", (), M, 40),
            ("hover_tile", (), (2059, 295), 1), ("rclick_tile", {"MouseRight"}, (2059, 295), 1), ("open", (), (2059, 295), 3),
            ("hover", (), PORTAL, 1), ("rclick_portal", {"MouseRight"}, PORTAL, 1), ("closed", (), PORTAL, 3),
            ("rclick_portal", {"MouseRight"}, PORTAL, 1), ("open", (), PORTAL, 3),
            ("hover_tile", (), (2059, 295), 1), ("rclick_tile", {"MouseRight"}, (2059, 295), 1), ("after", (), (2059, 295), 3)]),
}
for name, sc in SC.items():
    if len(sys.argv) > 1 and name not in sys.argv[1:]: continue
    o = run(name, sc["items"], sc["script"], slots=(0, 1), interact=sc["interact"], doc=sc["doc"])
    show(o, every=1000, slot="1" if False else "0")
