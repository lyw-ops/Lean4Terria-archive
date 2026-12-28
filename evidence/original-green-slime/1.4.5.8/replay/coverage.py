#!/usr/bin/env python3
"""Which Green Slime paths the vanilla captures actually exercise, counted from the original's values only.

usage: coverage.py CASE.txt ...  -> table on stdout (also used for REPORT.md / COVERAGE.md)"""
import sys, struct, collections

def f(bits): return struct.unpack("<f", struct.pack("<I", int(bits) & 0xffffffff))[0]

def frames(path):
    meta, out = {}, []
    for line in open(path):
        if line.startswith("world "): meta["day"] = line.split()[1] == "1"
        if line.startswith("case "): meta["name"] = line.split()[1]
        if line.startswith("event "): meta.setdefault("events", []).append(line.split()[1:])
        if line.startswith("expect "):
            w = line.split()
            d = dict(x.split("=", 1) for x in w[2:])
            d["k"] = int(w[1]); out.append(d)
    return meta, out

C = collections.Counter()
items = collections.Counter()
cases_with = collections.defaultdict(set)
total = 0
for path in sys.argv[1:]:
    meta, fr = frames(path)
    name = meta["name"]
    for prev, cur in zip(fr, fr[1:]):
        total += 1
        def hit(key, cond=True):
            if cond: C[key] += 1; cases_with[key].add(name)
        if cur["active"] == "0":
            hit("inactive frames"); continue
        a0p, a0 = f(prev["ai0"]), f(cur["ai0"])
        vy = f(cur["velocity"].split(",")[1]); vx = f(cur["velocity"].split(",")[0])
        pvy = f(prev["velocity"].split(",")[1])
        hit("first frame: ai[2] 0 -> 1, ai[0] = -100", prev["ai2"] == "0" and f(cur["ai2"]) == 1)
        hit("jump: long (vy = -8)", a0 == -200 and a0p != -200)
        hit("jump: short/normal (vy = -6), next stage -1120", a0 == -1120 and a0p != -1120)
        hit("jump: normal (vy = -6), next stage -2120", a0 == -2120 and a0p != -2120)
        hit("ground pause frames (vy == 0 before gravity)", cur["aiAction"] == "1")
        hit("aggressive timer (+2 per grounded frame)", a0 - a0p == 2 and a0p < 0)
        hit("passive timer (+1 per grounded frame)", a0 - a0p == 1 and a0p < 0)
        hit("turn after long jump (ai[2] = 200)", f(cur["ai2"]) == 200 and f(prev["ai2"]) != 200)
        hit("turn cool-down frames (1 < ai[2] < 200)", 1 < f(cur["ai2"]) < 200)
        hit("direction changed", cur["direction"] != prev["direction"])
        hit("directionY changed", cur["directionY"] != prev["directionY"])
        hit("target changed", cur["target"] != prev["target"])
        hit("collideX", cur["collideX"] == "1")
        hit("collideY", cur["collideY"] == "1")
        hit("airborne collideX with |vx| = 0.2 (push back 1.4)", cur["collideX"] == "1" and abs(vx) == f(0x3E4CCCCD))
        hit("head bump (Collision.up -> vy = 0.01)", cur["velocity"].split(",")[1] == str(0x3C23D70A))
        hit("stairFall set", cur["stairFall"] == "1")
        hit("gfxOffY != 0 (stair step smoothing)", cur["gfxOffY"] != "0")
        hit("air steering frames (|vx| changing while airborne)", pvy != 0 and vy != 0 and cur["velocity"] != prev["velocity"])
        hit("frame.Y advanced", cur["frame.Y"] != prev["frame.Y"])
        hit("frame.Y wrapped to 0", prev["frame.Y"] != "0" and cur["frame.Y"] == "0")
        hit("hit wake (life < lifeMax)", int(cur["life"]) < int(cur["lifeMax"]))
        hit("timeLeft refreshed (player near screen)", int(cur["timeLeft"]) == 749)
        hit("timeLeft running down (player off screen)", int(cur["timeLeft"]) < 749)
        hit("Main.rand drawn this frame", cur["rng"] != prev["rng"])
        hit("NPC.gravity below 0.3 (space gravity)", f(cur["NPC.gravity"]) < f(0x3E99999A))
        hit("colour changed (item tint)", cur["color"] != prev["color"])
        hit("defense changed by an item", cur["defense"] != "0")
    for d in fr[1:2]: items[int(f(d["ai1"]))] += 1
    if fr and fr[-1]["active"] == "0": C["cases ending inactive"] += 1; cases_with["cases ending inactive"].add(name)

print("frames after frame 0: %d in %d cases" % (total, len(sys.argv) - 1))
w = max(len(k) for k in C)
for k, v in C.most_common():
    cs = sorted(cases_with[k])
    print("%-*s %7d   cases: %d (%s%s)" % (w, k, v, len(cs), ", ".join(cs[:4]), ", ..." if len(cs) > 4 else ""))
print("ai[1] after the first update (item inside the slime):", dict(sorted(items.items())))
