#!/usr/bin/env python3
"""work/icons_*.json (cp_icons.py) -> ../cases/icons.txt for replay/Icons.lean.
  state K DISCO_R DISCO_G DISCO_B GFADE ESSSCALE_BITS MISC GLOBALTIME_BITS
  d T STATE CTX SCALE_BITS white|disabled N      then N lines:  s TEX F0 .. F12 COLOR EFFECTS
usage: cp_icons_tolean.py ../work ../cases"""
import sys, os, json, glob, struct
f2b = lambda x: struct.unpack("<I", struct.pack("<f", x))[0]
work, out = sys.argv[1], sys.argv[2]
L, states, n = [], None, 0
for f in sorted(glob.glob(os.path.join(work, "icons_*.json")), key=lambda p: (p.split("_")[-2] == "extra", int(p.split("_")[-2]) if p.split("_")[-2] != "extra" else 0)):
    d = json.load(open(f))
    if states is None:
        states = d["states"]
        for k, st in enumerate(states):
            L.append("state %d %d %d %d %d %d %d %d" % (k, st["discoR"], st["discoG"], st["discoB"], st["gFade"],
                     f2b(st["essScale"]), st["misc"], f2b(st["gt"])))
    for r in d["runs"]:
        sp = d["res"][r["tag"] + ".sprites"]
        L.append("d %d %d %d %d %s %d" % (r["t"], r["state"], r["ctx"], f2b(r["scale"]), r["color"], len(sp)))
        for x in sp: L.append("s %s %s %d %d" % (x["tex"], " ".join(map(str, x["f"])), x["color"], x["effects"]))
        n += 1
open(os.path.join(out, "icons.txt"), "w").write("\n".join(L) + "\n")
print(n, "draws ->", os.path.join(out, "icons.txt"))
