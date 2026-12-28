import os, struct, json
from plrlib import *
HERE = os.path.dirname(os.path.abspath(__file__))
WORLD = os.path.join(HERE, "work", "seed42_recipes.wld")      # private copy of the seed42 .wld
AXE = 3506
PF = [("position", "vec2"), ("velocity", "vec2"), ("direction", "i32"), ("controlLeft", "bool"), ("controlRight", "bool"),
      ("controlJump", "bool"), ("controlUseItem", "bool"), ("releaseUseItem", "bool"), ("itemAnimation", "i32"), ("itemAnimationMax", "i32"),
      ("itemTime", "i32"), ("itemTimeMax", "i32"), ("toolTime", "i32"), ("tileTargetX", "i32"), ("tileTargetY", "i32"), ("statLife", "i32")]

def setup(s, inv=((0, AXE, 1),)):
    """seed42 copy loaded by the dedicated-server path; local player 1 spawned; client-only objects stubbed (see REPORT)."""
    host_base(s, WORLD)
    s.new_player(); s.register(WHO); s.setf("player", "active", "bool", True); s.spawn(1)
    s.setf("Main", "myPlayer", "i32", WHO)
    s.setf("player", "isControlledByFilm", "bool", True)
    for slot, item, n in inv: s.setinv(slot, item, n)

def tick(s, ctl, mouse):
    s.swap("UpdatePlayers")
    for k in ("controlLeft", "controlRight", "controlJump", "controlUseItem"):
        s.setf("player", k, "bool", bool(ctl.get(k)))
    if mouse:
        s.setf("Main", "screenPosition", "vec2", (0.0, 0.0))
        s.setf("Main", "mouseX", "i32", mouse[0] * 16 + 8); s.setf("Main", "mouseY", "i32", mouse[1] * 16 + 8)
    s.calli("Update", WHO)
