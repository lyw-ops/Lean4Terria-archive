#!/usr/bin/env python3
"""Where does vanilla HitTile keep a second cell of the same object?  Same fixture as capture2 safe_alternate_tl_br,
run to just after the 2nd hit (Bottom-right cell, t30), then dump every HitTile.data slot with a non-zero field,
HitTile.order[0..9] and bufferLocation.  -> work/probe_hitslots.json"""
import json
from capture2 import *
c = SCN["safe_alternate_tl_br"]
bank = BANKOF[c[0]]
def pre(s):
    put(s, bank, 0, 9, 7)
    for x in range(2057, 2060):
        for y in (294, 295): s.tile(dict(x=x, y=y, type=0, active=False))
    for x, y, t, fx, fy in c[1]: s.tile(dict(x=x, y=y, type=t, frameX=fx, frameY=fy))
f = Session([(2, 3509, 1)], 2057, 296, BOX, "probe_hitslots", chests=True, pre=pre)
for _ in range(10): f.tick("settle")
f.tick("select_pickaxe", {"Hotbar3"})
for _ in range(3): f.tick("idle")
out = {}
def dump(tag):
    s = f.s
    for k in range(501):
        for fl in ("X", "Y", "damage", "type", "timeToLive"):
            player_reg(s); regf(s, "hitTile"); regf(s, "data"); regidx(s, k); regf(s, fl)
            s.callm2("%s.%d.%s" % (tag, k, fl), "reg", "ToString", [], ret="str")
    for k in range(10):
        player_reg(s); regf(s, "hitTile"); regf(s, "order"); regidx(s, k); s.callm2("%s.order%d" % (tag, k), "reg", "ToString", [], ret="str")
    player_reg(s); regf(s, "hitTile"); regf(s, "bufferLocation"); s.callm2("%s.buf" % tag, "reg", "ToString", [], ret="str")
for k in range(17):
    f.tick("pick", {"MouseLeft"}, c[2](k))
    if k in (0, 15, 16): dump("k%d" % k)
box0, ticks = f.run(); r = dict(f.res)
for tag in ("k0", "k15", "k16"):
    slots = []
    for k in range(501):
        d = {fl: int(r["%s.%d.%s" % (tag, k, fl)]["ret"]) for fl in ("X", "Y", "damage", "type", "timeToLive")}
        if any(d.values()): slots.append(dict(slot=k, **d))
    out[tag] = dict(slots=slots, order=[int(r["%s.order%d" % (tag, k)]["ret"]) for k in range(10)], bufferLocation=int(r["%s.buf" % tag]["ret"]))
    print(tag, "target", c[2](int(tag[1:])), out[tag])
json.dump(out, open("work/probe_hitslots.json", "w"), indent=1)
