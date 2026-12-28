#!/usr/bin/env python3
"""Vanilla clocks of the icon globals: Main.DoUpdate_AnimateDiscoRGB (instance), Main.DoUpdate_AnimateVisualPlayerAura,
Player.UpdateMiscCounter, run TICKS times from the host's start state; every value after each tick.
usage: cp_clocks.py TICKS -> ../work/clocks.json and ../cases/clocks.txt"""
import sys, os, json, struct
CP_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, CP_HERE)
GRID_PROBE = os.path.normpath(os.path.join(CP_HERE, "..", "..", "probe"))
sys.path.insert(0, GRID_PROBE); os.chdir(GRID_PROBE)
import cp_order  # noqa: F401
from gg_capture import *  # noqa: E402
OUT = os.path.normpath(os.path.join(CP_HERE, ".."))
n = int(sys.argv[1])
s, world = setup("cpk2")
def read(p):
    for f in ("DiscoR", "DiscoG", "DiscoB", "gFadeDir"): sf2reg(s, "Terraria.Main", f); toint(s, p + f)
    sf2reg(s, "Terraria.Main", "gFade"); toint(s, p + "gFade")
    sf2reg(s, "Terraria.Main", "gFader"); regval(s, p + "gFader", "f32")
    sf2reg(s, "Terraria.Main", "instance"); regf(s, "DiscoStyle"); toint(s, p + "DiscoStyle")
    player_reg(s); regf(s, "miscCounter"); toint(s, p + "misc")
read("t0.")
for k in range(1, n + 1):
    s.callm2("d", "maininst", "DoUpdate_AnimateDiscoRGB", [])
    s.callm2("a", "static", "DoUpdate_AnimateVisualPlayerAura", [], static_type="Terraria.Main")
    s.callm2("m", "player", "UpdateMiscCounter", [])
    read("t%d." % k)
res, log = run_named("cpk2", s); os.remove(world)
r = dict((t, v["ret"] if isinstance(v, dict) and "ret" in v else v) for t, v in res)
json.dump(r, open(os.path.join(OUT, "work", "clocks.json"), "w"))
L = ["c %d %d %d %d %d %d %d %d %d" % (k, r["t%d.DiscoR" % k], r["t%d.DiscoG" % k], r["t%d.DiscoB" % k], r["t%d.DiscoStyle" % k],
     r["t%d.gFade" % k], r["t%d.gFader" % k], r["t%d.gFadeDir" % k], r["t%d.misc" % k]) for k in range(n + 1)]
open(os.path.join(OUT, "cases", "clocks.txt"), "w").write("\n".join(L) + "\n")
print(n, "ticks")
