#!/usr/bin/env python3
"""Replica vs original NPC stage: for every recorded frame the end-of-stage "UpdateNPCs" table and every watched slot's
key fields must be identical.  usage: critter_compare.py work/REPLICA.json work/ORIGINAL.json"""
import sys, json
R = json.load(open(sys.argv[1])); O = json.load(open(sys.argv[2]))
fr, fo = R["flat"], O["flat"]
bad = 0; n = 0
for k in range(R["first"], R["last"] + 1):
    n += 1
    keys = [x for x in fo if x.startswith("f%d.n1." % k) or x.startswith("f%d.N." % k) or x.startswith("f%d.s1." % k)]
    diff = [x for x in keys if fr.get(x) != fo[x]]
    if diff:
        bad += 1
        if bad <= 5: print("frame", k, "differs:", diff[:6])
    for t in ("offSetDelayTime", "afterPartyOfDoom", "brainOfGravity"):
        v = fr.get("f%d.R.st.%s" % (k, t))
        if v not in (0, False, -1): print("frame", k, t, "=", v)
print("frames %d, replica identical to the original NPC stage in %d" % (n, n - bad))
