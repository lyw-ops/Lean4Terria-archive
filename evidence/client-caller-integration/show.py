"""Compact view of a native.json (reading aid only)."""
import json, sys
d = json.load(open(sys.argv[1]))
lo = int(sys.argv[2]) if len(sys.argv) > 2 else 1
hi = int(sys.argv[3]) if len(sys.argv) > 3 else 10**9
prev = None
for r in d["rows"]:
    p, i, c = r["player"], r["input"], r["count"]
    s = p["selection"]
    line = (f'{r["tick"]:4d} k={",".join(x.replace("Hotbar","H").replace("MouseLeft","L") for x in i["keys"]):8s}'
            f'{" ui" if i["mouseInterface"] else "   "}{" inv" if i["inventoryOpen"] else "    "}'
            f'{" w%+d" % i["wheel"] if i["wheel"] else ""}{" ch%d" % i["changeItem"] if i["changeItem"] is not None else ""}'
            f'{" cur" + str(i["cursor"]) if i["cursor"] else ""}'
            f' | sel {s["selected"]},{s["hotbar"]},{s["buffered"]},{s["overridden"]} held {p["heldType"]}'
            f' anim {p["itemAnimation"]}/{p["itemAnimationMax"]} time {p["itemTime"]}/{p["itemTimeMax"]}'
            f' use {int(p["controlUseItem"])} rel {int(p["releaseUseItem"])} dly {int(p["delayUseItem"])} blk {int(p["blockMouse"])}'
            f' mouse {p["mouseItem"][:2]} z {int(p["ZoneWaterCandle"])}{int(p["ZonePeaceCandle"])}{int(p["ZoneShadowCandle"])}'
            f' buffs {[(a, b) for a, b in zip(p["buffType"], p["buffTime"]) if a]} afk {p["afkCounter"]}'
            f' items {[(x["slot"], x["type"], x["stack"]) for x in r["items"]]}'
            f' draws {[(x["engineState"][:4], x["lastScanTime"] - 65536, "%d%d%d" % (x["ZoneWaterCandle"], x["ZonePeaceCandle"], x["ZoneShadowCandle"])) for x in r["draws"]]}')
    if lo <= r["tick"] <= hi:
        print(line)
