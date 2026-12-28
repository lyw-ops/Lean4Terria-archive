"""Condense a native capture into the replay input (one JSON file): per frame only the injected inputs
(swing fields, RNG and dust occupancy at ItemCheck_UseMiningTools entry) and the compared outputs
(events between MineEntry and MineExit, RNG at MineExit, player, HitTile, box cells, world items).
usage: compact.py capture/native.json out.json"""
import json, sys
d = json.load(open(sys.argv[1]))
KEEP = {"actual", "pick", "addDamage", "addDamageResult", "kill", "soundRequest", "soundReturn", "dustReturn",
        "itemReturn", "square", "tileFrameReset", "addWater"}
def cell(c): return [c["x"], c["y"], int(c["active"]), c["type"], c["liquid"], int(c["lava"]), int(c["half"]), c["slope"], c["frameNumber"]]
def rng(r): return r["table"] + [r["inext"]]
out = dict(desktopSha256=d["desktopSha256"], soundVolume=d["env"]["soundVolume"], scenarios=[])
for r in d["results"]:
    sc, st = r["scenario"], r["start"]
    o = dict(name=r["name"], item=st["item"], getGoodWorld=sc.get("getGoodWorld", False), maxTilesX=sc["maxTilesX"], maxTilesY=sc["maxTilesY"], worldSurface=sc["worldSurface"],
             tileRangeX=st["tileRangeX"], tileRangeY=st["tileRangeY"], position=st["player"]["position"], width=st["width"], height=st["height"],
             pickSpeed=st["pickSpeed"], screenPosition=st["screenPosition"], startBox=[cell(c) for c in st["box"]],
             startPoundRelease=st["player"]["poundRelease"], frames=[])
    for f in r["frames"]:
        assert f["failure"] is None
        ev = f["events"]; ks = [e["kind"] for e in ev]
        assert ks.count("mineEntry") == 1 and ks.count("mineExit") == 1, (r["name"], f["t"])
        a, b = ks.index("mineEntry"), ks.index("mineExit")
        entry = ev[a]["data"]
        events = []
        for e in ev[a + 1:b]:
            if e["kind"] not in KEEP: continue
            x = dict(e["data"] or {}); x["kind"] = e["kind"]
            if e["kind"] == "dustReturn":
                if x["slot"] >= 6000: continue
                p = x["particle"]; x = dict(kind="dust", slot=p["slot"], type=p["type"], position=p["position"], velocity=p["velocity"], scale=p["scale"],
                                            rotation=p["rotation"], alpha=p["alpha"], noGravity=p["noGravity"], color=p["color"], frame=p["frame"])
            if e["kind"] == "itemReturn":
                it = x["item"]; x = dict(kind="item", slot=x["slot"], type=it["type"], stack=it["stack"], position=it["position"], velocity=it["velocity"])
            events.append(x)
        outside = [k for k in ks[:a] + ks[b + 1:] if k in ("dustReturn", "itemReturn", "kill", "addDamage")]
        p = f["after"]["player"]
        o["frames"].append(dict(t=f["t"], hold=f["hold"], target=f["target"],
            entry=dict(rng=rng(ev[a]["rng"]), toolTime=entry["toolTime"], itemAnimation=entry["itemAnimation"], itemTime=entry["itemTime"],
                       controlUseItem=entry["controlUseItem"], releaseUseItem=entry["releaseUseItem"], poundRelease=entry["poundRelease"],
                       tx=entry["tx"], ty=entry["ty"], dust=entry["dust"]),
            exitRng=rng(ev[b]["rng"]), events=events, outside=outside,
            after=dict(itemAnimation=p["itemAnimation"], itemAnimationMax=p["itemAnimationMax"], itemTime=p["itemTime"], itemTimeMax=p["itemTimeMax"],
                       toolTime=p["toolTime"], poundRelease=p["poundRelease"], cursorItemIconEnabled=p["cursorItemIconEnabled"],
                       hitSlots=f["after"]["hitTile"]["slots"], order=f["after"]["hitTile"]["order"], buffer=f["after"]["hitTile"]["buffer"],
                       box=[cell(c) for c in f["after"]["box"]],
                       items=[[i["slot"], i["type"], i["stack"]] + i["position"] + i["velocity"] for i in f["after"]["items"]])))
    out["scenarios"].append(o)
json.dump(out, open(sys.argv[2], "w"))
print(len(out["scenarios"]), sum(len(s["frames"]) for s in out["scenarios"]))
