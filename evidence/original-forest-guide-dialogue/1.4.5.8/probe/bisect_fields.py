#!/usr/bin/env python3
"""find which statics/player getters are missing in this build (each tried in its own host run)"""
import sys
from forestlib import *
world = os.path.join(WORK, "bis.wld")
def tryit(fn, name):
    s = CStream(); shutil.copyfile(SOURCE, world); os.chmod(world, 0o644)
    setup(s, world, []); fn(s)
    try: run_named("bis", s); return True
    except SystemExit: print("FAIL", name); return False
for t, f, k in STATICS: tryit(lambda s: s.gets("x", t, f, k), f)
for f, k in PLAYER_F: tryit(lambda s: (player_reg(s), regf(s, f), regval(s, "x", k)), f)
for z in ZONES: tryit(lambda s: (player_reg(s), s.callm2("x", "reg", "get_" + z, [], ret="bool")), z)
os.remove(world)
