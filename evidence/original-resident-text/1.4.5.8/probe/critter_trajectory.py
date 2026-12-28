#!/usr/bin/env python3
"""Per-frame table of the watched NPC from a critter capture (replica mode, which critter_compare.py checks against the
original NPC stage): state after its UpdateNPC, its draws on the shared "UpdateNPCs" stream, the draws made before its
turn in the same stage (lower slots), and the player's nearbyActiveNPCs before/after its turn.
usage: critter_trajectory.py work/NAME.json > ../trajectory.txt"""
import sys, os, json, struct
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "tools"))
from placelib import draws_between
D = json.load(open(sys.argv[1])); F = D["flat"]; w = D["watch"]
def f32(b): return struct.unpack("<f", struct.pack("<I", b & 0xFFFFFFFF))[0]
def v(x): return "%r,%r" % (f32(x[0]), f32(x[1]))
tab = lambda key: [F[key + "%d" % i] for i in range(56)]
inext = 0; prev = tab("npcstream0.rng")
def adv(t):
    global inext, prev
    n = 0
    if t != prev: n, inext = draws_between(inext, prev, t)
    prev = t; return n
print("# seed 42 Guide path, bunny slot %d (type 46); host fixture = dedicated-server process, desktop update order" % w)
print("# frame  before(n draws by slots < %d this stage)  own draws  position  velocity  ai0 ai1  localAI3  dir sprDir  wet wetCount  collideX collideY  frame.Y frameCounter  timeLeft  friendly immunityCounter  near0->near1" % w)
for k in range(1, D["last"] + 1):
    adv(tab("f%d.n0.rng" % k))
    if "f%d.R.u0.rng0" % k in F:
        before = adv(tab("f%d.R.u0.rng" % k)); own = adv(tab("f%d.R.u1.rng" % k))
        b = "f%d.R.b1." % k
        print("%d %d %d %s %s %r %r %r %d %d %d %d %d %d %d %s %d %d %d %r->%r" % (k, before, own, v(F[b + "position"]), v(F[b + "velocity"]),
              f32(F[b + "ai0"]), f32(F[b + "ai1"]), f32(F[b + "localAI3"]), F[b + "direction"], F[b + "spriteDirection"], F[b + "wet"],
              F[b + "wetCount"], F[b + "collideX"], F[b + "collideY"], F[b + "frame.Y"], F[b + "frameCounter"], F[b + "timeLeft"],
              F[b + "friendly"], F[b + "catchableNPCTempImmunityCounter"], f32(F["f%d.R.near0" % k]), f32(F["f%d.R.near1" % k])))
    adv(tab("f%d.n1.rng" % k))
