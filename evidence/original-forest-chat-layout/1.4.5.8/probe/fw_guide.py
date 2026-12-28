#!/usr/bin/env python3
"""Guide (type 22) in a continuous capture: slot, activity, position relative to the player, and townNPCs per frame.
usage: fw_guide.py work/NAME.json"""
import sys, json, struct
from collections import Counter
fb = lambda b: struct.unpack('<f', struct.pack('<I', b & 0xffffffff))[0]
D = json.load(open(sys.argv[1])); F = D["flat"]; n = D["frames"]
print(sys.argv[1], "| townNPCs before Player.Spawn:", F["prespawn.townNPCs"], "after spawn (+ scan if any):", F["spawned.pl.townNPCs"])
town = Counter(); gone = None; far = 0; maxd = (0, 0)
for k in range(1, n + 1):
    town[F["f%d.P.pl.townNPCs" % k]] += 1
    g = [i for i in range(40) if F["f%d.S.n%d.active" % (k, i)] and F["f%d.S.n%d.netID" % (k, i)] == 22]
    if not g:
        if gone is None: gone = k
        continue
    i = g[0]
    gx = fb(F["f%d.S.n%d.position" % (k, i)][0]) + F["f%d.S.n%d.width" % (k, i)] / 2
    gy = fb(F["f%d.S.n%d.position" % (k, i)][1]) + F["f%d.S.n%d.height" % (k, i)] / 2
    px = fb(F["f%d.P.pl.position" % k][0]) + 10; py = fb(F["f%d.P.pl.position" % k][1]) + 21
    dx, dy = abs(gx - px), abs(gy - py)
    maxd = (max(maxd[0], dx), max(maxd[1], dy))
    if dx >= 1920 or dy >= 1200: far += 1
print("townNPCs per frame:", dict(town), "| Guide missing from frame:", gone, "| frames with the Guide outside 3840x2400 around the player:", far,
      "| max |dx|, |dy| px:", maxd)
