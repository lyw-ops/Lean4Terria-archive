#!/usr/bin/env python3
"""Milestone 3: Chester (960, aiStyle 26) boundary traces. Eye Bone used at t6 with the mouse left of the player.
Fixtures (applied in the Players-stage hook, after Player.Update): raw tile writes (SETTILE, before the first frame;
listed in the trace under "tiles" so the Lean replay applies the same edits), player teleports (position write +
fallStart reset every frame so landings do no fall damage), Player.ClearBuff(331).  -> ../traces/eb_*.json"""
import sys
from capture import *
ML = ("px", 32700, 4715)
def tiles_pre(tiles):
    def pre(s):
        for t in tiles: s.tile(t)
    return pre
def stone(x, y, **kw): return dict(x=x, y=y, type=1, frameX=0, frameY=0, **kw)
def hook(teleport=None, clear_buff=False, keep_fall=True):
    def h(s, p):
        if teleport: s.setf("player", "position", "vec2", teleport)
        if clear_buff: s.callm2(p + "clearbuff", "player", "ClearBuff", [("i32", 331)])
        if keep_fall:
            s.getf(p + "pos", "player", "position", "vec2")
    return h
def fallguard(s, p):
    # fallStart = current tile row, so a landing never deals fall damage (Player.Update reads it on landing)
    s.callm2(p + "fs", "player", "get_Bottom", [], ret="vec2") if False else None
BASE = [("settle", (), ML, 5), ("use", {"MouseLeft"}, ML, 1)]
SC = {
 "eb_step1": dict(tiles=[stone(2058, 295)], doc="one stone block at (2058,295) between the player and Chester's target: StepUp",
    script=BASE + [("stand", (), ML, 90)]),
 "eb_wall2": dict(tiles=[stone(2058, 294), stone(2058, 295)], doc="2-high wall at x 2058: blocked, jump",
    script=BASE + [("stand", (), ML, 120)]),
 "eb_wall3": dict(tiles=[stone(2058, y) for y in (293, 294, 295)], doc="3-high wall at x 2058",
    script=BASE + [("stand", (), ML, 120)]),
 "eb_wall5": dict(tiles=[stone(2058, y) for y in range(291, 296)], doc="5-high wall at x 2058",
    script=BASE + [("stand", (), ML, 120)]),
 "eb_slope_half": dict(tiles=[stone(2057, 295, slope=1), stone(2058, 294, slope=1), stone(2058, 295), stone(2059, 294), stone(2059, 295),
                              stone(2060, 294, halfBrick=True), stone(2060, 295), stone(2061, 295, slope=2)],
    doc="ramp of slopes 1, a half brick and a slope 2 to the right of the player", script=BASE + [("stand", (), ML, 120)]),
 "eb_ramp": dict(tiles=[stone(2057, 295, slope=2), stone(2058, 295), stone(2058, 294, slope=2), stone(2059, 293, slope=2), stone(2059, 294), stone(2059, 295),
                        stone(2060, 293), stone(2060, 294), stone(2060, 295), stone(2061, 293, slope=1), stone(2061, 294), stone(2061, 295),
                        stone(2062, 294, slope=1), stone(2062, 295), stone(2063, 295, slope=1)],
    doc="stone hill of slopes 2 (up) and 1 (down), peak x 2060: Chester climbs to its target, then the player walks over the hill and back",
    script=BASE + [("stand", (), ML, 60), ("right", {"Right"}, ML, 60), ("stand2", (), ML, 40), ("left", {"Left"}, ML, 70), ("stop", (), ML, 40)]),
 "eb_wall6": dict(tiles=[stone(2058, y) for y in range(290, 296)], doc="6-high wall at x 2058: SolidTile(x, y-5) true, jump -11.1",
    script=BASE + [("stand", (), ML, 120)]),
 "eb_open_idle": dict(tiles=[stone(2058, 295)], interact=[(0, "MoneyTrough")],
    doc="eb_step1 layout; Chester idles near x 32946 by t80; right-click it at t98 (opening frames 13, 14-18), close at t139 (frame 19, then idle)",
    script=BASE + [("stand", (), ML, 90), ("hover", (), ("px", 32955, 4726), 1), ("rclick_open", {"MouseRight"}, ("px", 32955, 4726), 1),
                   ("open", (), ("px", 32955, 4726), 40), ("rclick_close", {"MouseRight"}, ("px", 32955, 4726), 1), ("closed", (), ("px", 32955, 4726), 40)]),
 "eb_turn": dict(tiles=[], doc="player walks right 40, left 70, right 40, stands 40: Chester follows and turns",
    script=BASE + [("stand", (), ML, 30), ("right", {"Right"}, ML, 40), ("left", {"Left"}, ML, 70), ("right2", {"Right"}, ML, 40), ("stop", (), ML, 40)]),
 "eb_far_fly": dict(tiles=[], doc="t50: player teleported to (32288,4678) on the hill 670 px left: Chester flies back (ai0 = 1) and lands",
    script=BASE + [("stand", (), ML, 43), ("teleport", (), ML, 1, hook(teleport=(32288.0, 4678.0))), ("wait", (), ML, 150)]),
 "eb_up300": dict(tiles=[], doc="t50: player lifted 330 px (y 4364): |dy| > 300 sends Chester flying; the player falls back",
    script=BASE + [("stand", (), ML, 43), ("lift", (), ML, 1, hook(teleport=(32880.0, 4364.0))), ("wait", (), ML, 120)]),
 "eb_teleport2000": dict(tiles=[], doc="t50: player lifted 2100 px (y 2594): Chester teleports to the player centre, both fall",
    script=BASE + [("stand", (), ML, 43), ("lift", (), ML, 1, hook(teleport=(32880.0, 2594.0))), ("wait", (), ML, 60)]),
 "eb_buff_removed": dict(tiles=[], doc="t50: Player.ClearBuff(331): petFlagChesterPet stays false, timeLeft runs out, Chester dies",
    script=BASE + [("stand", (), ML, 43), ("clear", (), ML, 1, hook(clear_buff=True)), ("wait", (), ML, 10)]),
}
if __name__ == "__main__":
    for name, sc in SC.items():
      if len(sys.argv) > 1 and name not in sys.argv[1:]: continue
      o = run(name, [(0, 5098, 1)], sc["script"], slots=(0, 1), interact=sc.get("interact", []), pre=tiles_pre(sc["tiles"]), doc=sc["doc"],
              meta=dict(tiles=sc["tiles"]))
      show(o, every=10, slot="0")
