"""Print one native timeline compactly. usage: show.py RUN_DIR [first last]"""
import json, sys
d = json.load(open(sys.argv[1] + "/native.json"))
lo, hi = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else (1, 10**9)
prev = d["start"]["count"]; prng = d["start"]["streams"]["UpdatePlayers"]["index"]
for r in d["rows"]:
    p, c = r["player"], r["count"]
    inv = [(i, x[0], x[1]) for i, x in enumerate(p["inventory"]) if x[0] in (148, 3117, 5322) or (x[0] and x[1] == 0)]
    if lo <= r["tick"] <= hi:
        print(r["tick"], ",".join(r["input"]["keys"]) or "-", "tgt", (p["tileTargetX"], p["tileTargetY"]), "anim", (p["itemAnimation"], p["itemAnimationMax"]),
              "time", (p["itemTime"], p["itemTimeMax"]), "rel", int(p["releaseUseItem"]), "blk", int(p["blockMouse"]), "dir", p["direction"],
              "sel", p["selectedItem"], "held", p["heldType"], "inv", inv, "mouse", p["mouseItem"][:2],
              "rngd", (r["rng"]["UpdatePlayers"]["index"] - prng) % 55,
              {k: c[k] - prev[k] for k in ("StartUse", "PlaceIt", "PlaceItSound", "KillTile", "NewDust", "UseSound", "CanPlace") if c[k] != prev[k]},
              [t[:4] + t[7:9] for t in r["tilesChanged"]],
              [b for b in zip(p["buffType"], p["buffTime"]) if b[0]], "zones", [int(p[z]) for z in ("ZoneWaterCandle", "ZonePeaceCandle", "ZoneShadowCandle")])
    prev = c; prng = r["rng"]["UpdatePlayers"]["index"]
