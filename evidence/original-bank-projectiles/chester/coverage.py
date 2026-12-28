"""Branch coverage of the vanilla Chester traces (which AI_026 paths the replayed frames exercised)."""
import json, glob, collections
cov = collections.Counter(); where = collections.defaultdict(set)
jumps = {-4.7: "jump -5.1", -6.7: "jump -7.1", -8.7: "jump -9.1", -9.7: "jump -10.1", -10.7: "jump -11.1"}
def hit(k, n): cov[k] += 1; where[k].add(n)
for p in sorted(glob.glob("traces/eb_*.json")):
    n = p.split("/")[-1][:-5]; d = json.load(open(p)); prev = None
    for f in d["frames"]:
        q = f["projectiles"]["0"]
        if q["type"] != 960: prev = None; continue
        if not q["active"]: hit("killed (timeLeft ran out)", n); prev = None; continue
        fr = q["frame"]
        hit("frame 13 (opening)" if fr == 13 else "frames 14-18 (open loop)" if 14 <= fr <= 18 else "frame 19 (closing)" if fr == 19 else
            "frames 0-3 (idle)" if fr <= 3 else "frame 4 (airborne/flying)" if fr == 4 else "frames 5-12 (walking)", n)
        if q["ai"][0] == 1.0: hit("ai0 = 1 fly back (tileCollide false)", n)
        vy = round(q["velocity"][1], 3)
        for v, name in jumps.items():
            if prev and abs(vy - v) < 1e-3 and prev["velocity"][1] >= 0: hit(name, n)
        if prev and q["ai"][0] == 0 and prev["ai"][0] == 1: hit("fly -> walk (landing rule)", n)
        if prev and abs(q["position"][1] - prev["position"][1]) > 1000: hit("teleport (> 2000 px)", n)
        if prev and q["velocity"][1] == 0 and prev["velocity"][1] == 0 and q["position"][1] != prev["position"][1]: hit("grounded y change (StepUp / slope)", n)
        if prev and q["direction"] != prev["direction"]: hit("direction flip", n)
        if f["player"]["chest"] == -2: hit("storage open (tracked)", n)
        prev = q
for k in sorted(cov): print("%-38s %5d  %s" % (k, cov[k], ", ".join(sorted(where[k]))))
