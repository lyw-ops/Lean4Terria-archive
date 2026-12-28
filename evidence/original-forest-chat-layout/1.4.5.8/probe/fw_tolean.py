#!/usr/bin/env python3
"""work/NAME.json (continuous capture, fullworld.py) -> ../cases/NAME.frames.txt for replay/Continuous.lean.

The static part (world, sets, tiles, the player's fixed fields) uses the same lines as tolean.py.  Then one block per frame:
  frame K timeBits dayTime windBits raining slimeRain bloodMoon eclipse invasion!=0 noSpawnCycle IsItAHappyWindyDay
  fplayer posXbits posYbits luckBits nearbyBits townNPCs active dead afkCounter
  fnpcs TYPE ...                   (types of the active NPCs before the spawn stage; netID mapped to type)
  expect DRAWS INEXT_BEFORE        (host draw count; the stream cursor before the frame, for resynchronising)
  espawn TYPE X Y                  (one per NPC the host's spawn stage added, Bottom = (X, Y))
  rng V0 … V55                     (SeedArray after the spawn stage)"""
import sys, os, json, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tolean
from placelib import draws_between
NETID_TYPE = {-3: 1, -4: 1, -7: 1, -8: 1, -9: 1, -10: 1}
def fb(b): return struct.unpack("<f", struct.pack("<I", b & 0xFFFFFFFF))[0]

def main(path):
    D = json.load(open(path)); F = D["flat"]; n = D["frames"]; name = os.path.basename(path)[:-5]
    slots = sorted({int(k.split(".n")[1].split(".")[0]) for k in F if k.startswith("f1.P.n")})
    p0 = {k[6:]: v for k, v in F.items() if k.startswith("p0.pl.")}
    cap = dict(scenario=name, source="continuous capture, seed42 small world with its NPCs", box=D["box"], tiles=F["tiles"],
               statics={k[3:]: v for k, v in F.items() if k.startswith("st:")}, getters={k[4:]: v for k, v in F.items() if k.startswith("get:")},
               arrays={k[4:]: v for k, v in F.items() if k.startswith("arr:")}, player=p0, active_npcs_before=[], players_active=[1], attempts=[])
    tmp = os.path.join(os.path.dirname(path), name + ".static.json"); json.dump(cap, open(tmp, "w"))
    out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(path))), "..", "cases", name + ".frames.txt")
    tolean.convert(tmp, out); os.remove(tmp)
    L = []
    inext = 0; prev = [F["stream0.rng%d" % i] for i in range(56)]
    L.append("stream0" + "".join(" %d" % v for v in prev))
    for k in range(1, n + 1):
        P = "f%d.P." % k
        b = [F["f%d.r1.rng%d" % (k, i)] for i in range(56)]
        d, inext2 = draws_between(inext, prev, b)
        st = lambda f: F[P + "st." + f]
        L.append("frame %d %d %d %d %d %d %d %d %d %d %d" % (k, tolean.b64(st("time")), int(st("dayTime")), tolean.b32(st("windSpeedTarget")), int(st("raining")),
                 int(st("slimeRain")), int(st("bloodMoon")), int(st("eclipse")), int(st("invasionType") != 0), int(st("noSpawnCycle")), int(st("IsItAHappyWindyDay"))))
        pos = F[P + "pl.position"]
        L.append("fplayer %d %d %d %d %d %d %d %d" % (pos[0] & 0xFFFFFFFF, pos[1] & 0xFFFFFFFF, F[P + "pl.luck"] & 0xFFFFFFFF,
                 F[P + "pl.nearbyActiveNPCs"] & 0xFFFFFFFF, int(F[P + "pl.townNPCs"]), int(F[P + "pl.active"]), int(F[P + "pl.dead"]), F[P + "pl.afkCounter"]))
        L.append("fnpcs" + "".join(" %d" % NETID_TYPE.get(F["f%d.P.n%d.netID" % (k, i)], F["f%d.P.n%d.netID" % (k, i)]) for i in slots if F["f%d.P.n%d.active" % (k, i)]))
        L.append("expect %d %d" % (d, inext))
        for i in slots:
            if F["f%d.S.n%d.active" % (k, i)] and not F["f%d.P.n%d.active" % (k, i)]:
                x = fb(F["f%d.S.n%d.position" % (k, i)][0]) + F["f%d.S.n%d.width" % (k, i)] / 2
                y = fb(F["f%d.S.n%d.position" % (k, i)][1]) + F["f%d.S.n%d.height" % (k, i)]
                assert x == int(x) and y == int(y)
                L.append("espawn %d %d %d" % (F["f%d.S.n%d.netID" % (k, i)], x, y))
        L.append("rng" + "".join(" %d" % v for v in b))
        prev = b; inext = inext2
    open(out, "a").write("\n".join(L) + "\n")
    print("wrote", os.path.normpath(out), n, "frames")

for p in sys.argv[1:]: main(p)
