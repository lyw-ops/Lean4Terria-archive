#!/usr/bin/env python3
"""Blind full-world scenarios aimed at EmergencyStacking (no heart/star older than 1200, so the pickup-replacement
rule never short-cuts it): clusters of same-type stacks, coins one short of promotion, prefixed weapons, stars,
view-rect edges, transfer chains, and worlds with nothing stackable (oldest-slot fallback, age ties).
Generated after the Lean module was frozen (lean-frozen-before-blind2.sha256).
usage: blind_emergency.py [seed]   -> ../results/blind_em<seed>/<name>.json"""
import json, os, sys, random
from throwlib import *
from scenarios import CX, CY

SEED = int(sys.argv[1]) if len(sys.argv) > 1 else 20261119
R = random.Random(SEED)

def away(edge=0.25):
    while True:
        dx, dy = R.randint(-2900, 2900), R.randint(-1000, 1000)
        if R.random() < edge: dx = R.choice([-1, 1]) * 1160 + R.choice([-9, -8, -1, 0, 1, 7, 8])
        if R.random() < edge / 2: dy = R.choice([-1, 1]) * 800 + R.choice([-9, -8, -1, 0, 1, 7, 8])
        if abs(dx) > 320 or abs(dy) > 320: return CX + dx, CY + dy

def world(kind):
    w = []
    centers = [away(0) for _ in range(R.randint(2, 8))]
    for i in range(400):
        age = R.choice([0, 0, R.randint(1, 50), R.randint(0, 5000)])
        if kind == "full":                                # nothing stackable: oldest-slot fallback
            w.append([*away(), R.choice([2, 3, 75]), 9999, R.choice([age, 777, 777])]); continue
        r = R.random()
        if r < 0.45:
            t = R.choice([2, 3, 75, 71, 72, 73, 74, 3822, 9])
            n = R.choice([1, 2, 5, 40, 98, 99]) if t in (71, 72, 73) else R.choice([1, 3, 50, 9990, 9998])
            if R.random() < 0.6:
                cx, cy = R.choice(centers); x, y = cx + R.randint(-300, 300), cy + R.randint(-300, 300)
                if abs(x - CX) < 320 and abs(y - CY) < 320: x = CX + 400
            else: x, y = away()
            w.append([x, y, t, n, age])
        elif r < 0.55:
            w.append([*away(), 4, 1, age, R.choice([81, 82])])
        elif r < 0.6:
            w.append([*away(), R.choice([58, 184]), 1, R.randint(0, 1200)])
        else:
            w.append([*away(), R.choice([2, 3, 9]), 9999, age])
    return w

S = {}
for k in range(12):
    kind = "full" if k in (3, 9) else "mixed"
    sc = dict(name="e%02d_%s" % (k, kind), inv=[[0, R.choice([2, 3, 75, 71]), R.randint(1, 60)]], world=world(kind),
              frames=[{"keys": ["throw"]}], track=sorted(R.sample(range(400), 6)) + [400])
    S[sc["name"]] = sc

if __name__ == "__main__":
    out = os.path.join(HERE, "..", "results", "blind_em%d" % SEED); os.makedirs(out, exist_ok=True)
    json.dump(S, open(os.path.join(HERE, "..", "cases", "blind_em_%d.json" % SEED), "w"))
    for n in S:
        o = run_scenario(S[n]); json.dump(o, open(os.path.join(out, n + ".json"), "w")); print(n)
