#!/usr/bin/env python3
"""Per-type tables the manual drop reads, from vanilla 1.4.5.8: ItemID.Sets.IsAPickup, DropWithGrabDelayForAllPlayers,
OverflowProtectionTimeOffset, ItemNoGravity, and EmergencyStacking.GroupLookup[type] (StackingPriority, DistanceStepSize).
-> ../data/sets.json"""
import json
from sortlib import *
s = base()
for f, k in (("IsAPickup", "bool"), ("DropWithGrabDelayForAllPlayers", "bool"), ("ItemNoGravity", "bool"), ("OverflowProtectionTimeOffset", "int")):
    s.dump_arr("set." + f, "Terraria.ID.ItemID+Sets", f, k)
for g in ("RareCurrency", "Equipment", "SilverCoins", "CopperCoins", "FallenStars", "Default"):
    pass
s.callm2("_gl", "static", "get_GroupLookup", [], ret="reg", static_type="Terraria.GameContent.EmergencyStacking")
s.callm2("glen", "reg", "get_Length", [], ret="i32")
N = 6196
for t in range(N):
    s.callm2("_gl", "static", "get_GroupLookup", [], ret="reg", static_type="Terraria.GameContent.EmergencyStacking"); regidx(s, t)
    regf(s, "StackingPriority"); s.callm2("p.%d" % t, "reg", "ToString", [], ret="str")
    s.callm2("_gl", "static", "get_GroupLookup", [], ret="reg", static_type="Terraria.GameContent.EmergencyStacking"); regidx(s, t)
    regf(s, "DistanceStepSize"); s.callm2("d.%d" % t, "reg", "ToString", [], ret="str")
for f in ("DefaultGrabDelay",):
    sf2reg(s, "Terraria.WorldItem", f); s.callm2("c." + f, "reg", "ToString", [], ret="str")
res, _ = run("export_sets", s); r = dict(res)
def arr(tag, kind):
    v = r[tag]; n = v[-1][1]
    return [1 if i in set(v[:-1]) else 0 for i in range(n)] if kind == "bool" else v[:-1]
out = {f: arr("set." + f, k) for f, k in (("IsAPickup", "bool"), ("DropWithGrabDelayForAllPlayers", "bool"), ("ItemNoGravity", "bool"), ("OverflowProtectionTimeOffset", "int"))}
out["groupLookupLength"] = r["glen"]["ret"]
out["stackingPriority"] = [int(r["p.%d" % t]["ret"]) for t in range(N)]
out["distanceStepSize"] = [int(r["d.%d" % t]["ret"]) for t in range(N)]
out["DefaultGrabDelay"] = int(r["c.DefaultGrabDelay"]["ret"])
json.dump(out, open(os.path.join(HERE, "..", "data", "sets.json"), "w"))
import collections
print({k: [t for t, v in enumerate(out[k]) if v] for k in ("IsAPickup", "DropWithGrabDelayForAllPlayers")})
print("overflow offsets", {t: v for t, v in enumerate(out["OverflowProtectionTimeOffset"]) if v})
print("priority x step", collections.Counter(zip(out["stackingPriority"], out["distanceStepSize"])), out["groupLookupLength"], out["DefaultGrabDelay"])
