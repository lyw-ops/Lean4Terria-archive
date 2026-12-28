#!/usr/bin/env python3
"""Milestone 2: Money Trough (item 3213 -> projectile 525, aiStyle 97) and Eye Bone (item 5098 -> 960 Chester, buff 331).
-> ../traces/mt_*.json, ../traces/eb_*.json"""
import sys
from capture import *
from dungeon import raw_piggy
M2 = ("px", 33000, 4715)          # aim straight right of the shoot origin (32890, 4715)
TROUGH = ("px", 32952, 4715)      # inside the trough hitbox once it has stopped (~62 px drift)
def fix(**kw):
    def h(s, p):
        if "timeLeft" in kw: proj_reg(s, 0); regsetf(s, "timeLeft", "i32", kw["timeLeft"])
    return h
def piggy(s): raw_piggy(s, 2060, 295)
SC = {
 "mt_open_close_walk": dict(items=[(0, 3213, 1)], interact=[(0, "MoneyTrough")], doc="use, drift until it stops (ai0 = 1), hover-bob, right-click open/close/reopen, walk left until it closes, stand",
    script=[("settle", (), M2, 5), ("use", {"MouseLeft"}, M2, 1), ("drift", (), M2, 75), ("hover", (), TROUGH, 1), ("rclick_open", {"MouseRight"}, TROUGH, 1),
            ("open", (), TROUGH, 5), ("rclick_close", {"MouseRight"}, TROUGH, 1), ("closed", (), TROUGH, 5), ("rclick_reopen", {"MouseRight"}, TROUGH, 1),
            ("open", (), TROUGH, 3), ("walk_left", {"Left"}, TROUGH, 45), ("stop", (), TROUGH, 120)]),
 "mt_aim_up_left": dict(items=[(0, 3213, 1)], interact=[], doc="aim up-left (32700,4600), 200 frames: drift, stop, two bob half-cycles",
    script=[("settle", (), M2, 5), ("use", {"MouseLeft"}, ("px", 32700, 4600), 1), ("drift", (), ("px", 32700, 4600), 200)]),
 "mt_replace": dict(items=[(0, 3213, 1)], interact=[], doc="second use 80 frames later: the older trough dies (aiStyle 97 keeps running its AI that frame)",
    script=[("settle", (), M2, 5), ("use", {"MouseLeft"}, M2, 1), ("drift", (), M2, 80), ("use2", {"MouseLeft"}, ("px", 32800, 4600), 1), ("drift", (), ("px", 32800, 4600), 20)]),
 "mt_expire_while_open": dict(items=[(0, 3213, 1)], interact=[(0, "MoneyTrough")], doc="opened, then timeLeft = 3 (fixture): trough dies, piggy bank closes",
    script=[("settle", (), M2, 5), ("use", {"MouseLeft"}, M2, 1), ("drift", (), M2, 75), ("hover", (), TROUGH, 1), ("rclick_open", {"MouseRight"}, TROUGH, 1),
            ("open", (), TROUGH, 2), ("set_timeleft", (), TROUGH, 1, fix(timeLeft=3)), ("open", (), TROUGH, 8)]),
 "mt_piggy_tile_same_storage": dict(items=[(0, 3213, 1)], interact=[(0, "MoneyTrough")], pre=piggy,
    doc="raw Piggy Bank tile at (2060,295)-(2061,295); tile right-click opens -2; trough right-click closes; trough opens; tile right-click closes",
    script=[("settle", (), M2, 5), ("use", {"MouseLeft"}, M2, 1), ("drift", (), M2, 75),
            ("hover_tile", (), (2060, 295), 1), ("rclick_tile", {"MouseRight"}, (2060, 295), 1), ("open", (), (2060, 295), 3),
            ("hover", (), TROUGH, 1), ("rclick_trough", {"MouseRight"}, TROUGH, 1), ("closed", (), TROUGH, 3),
            ("rclick_trough", {"MouseRight"}, TROUGH, 1), ("open", (), TROUGH, 3),
            ("hover_tile", (), (2060, 295), 1), ("rclick_tile", {"MouseRight"}, (2060, 295), 1), ("after", (), (2060, 295), 3)]),
 "eb_summon_follow": dict(items=[(0, 5098, 1)], interact=[(0, "MoneyTrough")], doc="Eye Bone: use (buff 331, Chester 960), stand 60, walk right 60, stand 60",
    script=[("settle", (), M2, 5), ("use", {"MouseLeft"}, M2, 1), ("stand", (), M2, 60), ("walk_right", {"Right"}, M2, 60), ("stand2", (), M2, 60)]),
 "eb_open_close_walk": dict(items=[(0, 5098, 1)], interact=[(0, "MoneyTrough")],
    doc="Eye Bone: Chester settles near x 32967 by t46; right-click open (t47), close (t50), reopen (t53), then walk left 80 frames while it follows, stand 40",
    script=[("settle", (), M2, 5), ("use", {"MouseLeft"}, M2, 1), ("stand", (), M2, 39), ("hover", (), ("px", 32975, 4726), 1),
            ("rclick_open", {"MouseRight"}, ("px", 32975, 4726), 1), ("open", (), ("px", 32975, 4726), 2), ("rclick_close", {"MouseRight"}, ("px", 32975, 4726), 1),
            ("closed", (), ("px", 32975, 4726), 2), ("rclick_reopen", {"MouseRight"}, ("px", 32975, 4726), 1), ("open", (), ("px", 32975, 4726), 2),
            ("walk_left", {"Left"}, ("px", 32975, 4726), 80), ("stop", (), ("px", 32975, 4726), 40)]),
 "eb_use_twice": dict(items=[(0, 5098, 1)], interact=[], doc="Eye Bone used twice 40 frames apart",
    script=[("settle", (), M2, 5), ("use", {"MouseLeft"}, M2, 1), ("stand", (), M2, 40), ("use2", {"MouseLeft"}, M2, 1), ("stand2", (), M2, 40)]),
}
for name, sc in SC.items():
    if len(sys.argv) > 1 and name not in sys.argv[1:]: continue
    o = run(name, sc["items"], sc["script"], slots=(0, 1), interact=sc["interact"], pre=sc.get("pre"), doc=sc["doc"])
    show(o, every=1000, slot="0")
