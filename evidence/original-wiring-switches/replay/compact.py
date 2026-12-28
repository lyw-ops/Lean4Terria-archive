"""Condense a native wiring capture into the replay input. usage: compact.py capture/native.json out.json"""
import json, sys
d = json.load(open(sys.argv[1]))
def rng(r): return r["table"] + [r["inext"]]
out = dict(desktopSha256=d["desktopSha256"], soundVolume=d["soundVolume"], scenarios=[])
for r in d["results"]:
    assert "setupFailure" not in r, r
    sc = r["scenario"]
    o = dict(name=r["name"], maxTilesX=sc["maxTilesX"], maxTilesY=sc["maxTilesY"], worldSurface=sc["worldSurface"],
             screenPosition=sc["screenPosition"], seed=sc["seed"], startRng=rng(r["start"]["rng"]), startBox=r["start"]["box"], presses=[])
    for p in r["presses"]:
        assert p["failure"] is None, p["failure"]
        events = []
        for e in p["events"]:
            x = dict(e["data"] or {}); x["kind"] = e["kind"]; events.append(x)
        o["presses"].append(dict(x=p["x"], y=p["y"], events=events, rng=rng(p["after"]["rng"]), box=p["after"]["box"]))
    out["scenarios"].append(o)
json.dump(out, open(sys.argv[2], "w"))
print(len(out["scenarios"]), sum(len(s["presses"]) for s in out["scenarios"]), sum(len(p["events"]) for s in out["scenarios"] for p in s["presses"]))
