"""Which water/honey paths the vanilla traces exercised."""
import json, glob, collections
cov = collections.Counter(); where = collections.defaultdict(set)
def hit(k, n): cov[k] += 1; where[k].add(n)
for p in sorted(glob.glob("traces/[wh]_*.json")):
    n = p.split("/")[-1][:-5]; d = json.load(open(p)); prev = None
    for f in d["frames"]:
        q = f["player"]
        if prev:
            if q["wet"] and not prev["wet"]: hit("enter liquid (wet false->true)", n)
            if prev["wet"] and not q["wet"]: hit("leave liquid (wet true->false)", n)
            if prev["wet"] and not q["wet"] and prev["jump"] > f["jumpHeight"] // 5 and q["jump"] == 6: hit("jump capped to jumpHeight/5 on leaving", n)
            if q["wetCount"] == 9 and prev["wetCount"] == 0: hit("wetCount reset to 10 (shown 9)", n)
            if q["jump"] == 30 and prev["jump"] == 0: hit("jump start in water (jumpHeight 30)", n)
            if q["jump"] == 15 and prev["jump"] == 0 and q["wet"]: hit("jump start in honey (jumpHeight 15)", n)
            if q["velocity"][1] == 0 and prev["velocity"][1] > 0 and q["wet"]: hit("landing while submerged", n)
        if q["wet"] and abs(q["velocity"][1] - q["maxFallSpeed"]) < 1e-6: hit("falling at liquid maxFallSpeed", n)
        if q["wet"] and q["velocity"][1] > q["maxFallSpeed"] + 1e-6: hit("faster than liquid cap (entry frame)", n)
        if q["wet"] and abs(q["velocity"][0]) > 0 and q["velocity"][1] == 0: hit("walking submerged", n)
        prev = q
for k in sorted(cov): print("%-40s %4d  %s" % (k, cov[k], ", ".join(sorted(where[k]))))
