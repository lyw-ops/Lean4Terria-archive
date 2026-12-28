#!/usr/bin/env python3
"""Blind scenarios, generated after the Lean module was frozen (lean-frozen-before-blind.sha256).
usage: blind.py [seed] [name ...]   -> ../results/blind/<name>.json  (default seed 20261117)"""
import json, os, sys, random
from throwlib import *
from scenarios import CX, CY, BOX, FULL

SEED = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 20261117
R = random.Random(SEED)
POOL = [2, 3, 9, 8, 23, 40, 75, 71, 72, 73, 74, 267, 29, 4, 1, 46, 3507, 5095, 3, 2]   # no 3822: Player.Update deletes it (medal_control.py)
PREFIXED = {4: [81, 82, 1, 2], 1: [15, 16], 46: [81, 59], 3507: [81, 82]}

def stack(t):
    if t in PREFIXED: return [t, 1, R.choice(PREFIXED[t] + [0])]
    return [t, R.choice([1, 2, 7, 30, 99, 100, 250]), 0]

def frames(n, inv_open_bias):
    out = []
    for _ in range(n):
        f = {}
        keys = []
        if R.random() < 0.45: keys.append("throw")
        if R.random() < 0.2: keys.append("Hotbar%d" % R.randint(1, 10))
        if R.random() < 0.15: keys.append(R.choice(["left", "right"]))
        if keys: f["keys"] = keys
        if R.random() < inv_open_bias: f["inventory"] = True
        if R.random() < 0.35:
            f["mouseRight"] = True; f["mouseRightRelease"] = R.random() < 0.7
        if R.random() < 0.1: f["chat"] = True
        if R.random() < 0.1: f["mouseInterface"] = True
        if R.random() < 0.15: f["seed"] = R.randint(1, 10 ** 6)
        out.append(f)
    return out

S = {}
for k in range(30):
    inv = []
    for slot in R.sample(range(50), R.randint(0, 12)):
        t, n, p = stack(R.choice(POOL)); inv.append([slot, t, n, p, int(R.random() < 0.2)])
    if R.random() < 0.15: inv = [list(r) for r in FULL]
    sc = dict(name="b%02d_controls" % k, inv=inv, frames=frames(R.randint(6, 14), R.choice([0.0, 0.5, 0.9])), track=list(range(8)))
    if R.random() < 0.6:
        t, n, p = stack(R.choice(POOL)); sc["mouse"] = [t, n, p, int(R.random() < 0.25)]
    if R.random() < 0.3: sc["noThrow"] = R.randint(1, 4)
    S[sc["name"]] = sc
S["b_turn_and_throw"] = dict(name="b_turn_and_throw", inv=[[0, 2, 10]], frames=[{"keys": ["right"]}] * 6 + [{"keys": ["left", "throw"]}, {}], track=[0])
for k in range(8):
    liq = [[x, y, R.choice([0, 0, 1, 2, 3]) and 0 or 0, 0] for x, y in []]
    cells = R.sample(BOX, R.randint(1, len(BOX)))
    liq = [[x, y, R.randint(1, 255), R.choice([0, 1, 2, 3])] for x, y in cells]
    S["b%02d_liquid" % k] = dict(name="b%02d_liquid" % k, inv=[[0, R.choice([2, 3, 9, 75]), R.randint(1, 50)]], liquids=liq, frames=[{"keys": ["throw"]}, {}], track=[0])

def away():
    while True:
        dx, dy = R.randint(-2700, 2700), R.randint(-1000, 1000)
        if R.random() < 0.25: dx = R.choice([-1, 1]) * (1160 + R.randint(-2, 2)) + R.choice([-8, 0, 8])   # view-rect edge
        if R.random() < 0.15: dy = R.choice([-1, 1]) * (800 + R.randint(-2, 2)) + R.choice([-8, 0, 8])
        if abs(dx) > 320 or abs(dy) > 320: return CX + dx, CY + dy

WTYPES = [(2, "max"), (2, "small"), (3, "small"), (71, "small"), (72, "small"), (73, "small"), (74, "small"), (75, "small"), (58, "one"),
          (184, "one"), (4, "pre"), (3822, "small")]
for k in range(10):
    w = []
    for i in range(400):
        t, kind = R.choice(WTYPES)
        n = 9999 if kind == "max" else 1 if kind in ("one", "pre") else R.choice([1, 3, 50, 99, 9998, 60, 40])
        if t in (71, 72, 73) and n > 99: n = R.choice([1, 50, 99])
        x, y = away()
        w.append([x, y, t, n, R.choice([0, 0, R.randint(0, 3000), R.randint(1100, 1300)]), R.choice([81, 82, 0]) if kind == "pre" else 0])
    sc = dict(name="b%02d_world" % k, inv=[[0, R.choice([2, 3, 9, 71]), R.randint(1, 60)]], world=w, frames=[{"keys": ["throw"]}],
              track=sorted(R.sample(range(400), 6)) + [400])
    if k % 3 == 0: sc["air"] = R.sample(range(400), R.randint(1, 3))
    S[sc["name"]] = sc

if __name__ == "__main__":
    out = os.path.join(HERE, "..", "results", "blind" if SEED == 20261117 else "blind%d" % SEED); os.makedirs(out, exist_ok=True)
    json.dump(S, open(os.path.join(HERE, "..", "cases", "blind_%d.json" % SEED), "w"))
    names = [a for a in sys.argv[1:] if not a.isdigit()] or list(S)
    for n in names:
        o = run_scenario(S[n]); json.dump(o, open(os.path.join(out, n + ".json"), "w"))
        print(n, "frames", len(o["frames"]))
