"""Print one native timeline compactly. usage: show.py RUN_DIR [first last]"""
import json, sys
d = json.load(open(sys.argv[1] + "/native.json"))
lo, hi = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else (1, 10**9)
NAMES = ("LookForTileInteractions", "TileInteractionsMouseOver", "TileInteractionsUse", "SendTileSquare", "PlaySound",
         "TileFrame", "SquareTileFrame", "KillTile", "NewDust", "DropSelectedItem", "StartUse", "ManageRightClick",
         "UpdateReleaseUseTile", "DropItemCheck")
SHORT = dict(LookForTileInteractions="look", TileInteractionsMouseOver="over", TileInteractionsUse="use",
             UpdateReleaseUseTile="rel", DropItemCheck="dropchk", ManageRightClick="mrc")
s = d["start"]["player"]
print("start", "relTile", int(s["releaseUseTile"]), "happened", int(s["tileInteractionHappened"]), "noThrow", s["noThrow"],
      "icon", (int(s["cursorItemIconEnabled"]), s["cursorItemIconID"]), d["start"]["light"])
prev = d["start"]["count"]; prng = d["start"]["streams"]["UpdatePlayers"]["index"]
for r in d["rows"]:
    p, c, i = r["player"], r["count"], r["input"]
    if lo <= r["tick"] <= hi:
        keys = ",".join(k.replace("Mouse", "M") for k in i["keys"]) or "-"
        print(r["tick"], keys + ("/ui" if i["mouseInterface"] else "") + ("/inv" if i["inventoryOpen"] else ""),
              "tgt", (p["tileTargetX"], p["tileTargetY"]), "noThrow", p["noThrow"],
              "icon", (int(p["cursorItemIconEnabled"]), p["cursorItemIconID"], p["cursorItemIconPush"], int(p["cursorItemIconReversed"]), p["cursorItemIconText"]),
              "ctl/rel/att/hap", "%d%d%d%d" % (p["controlUseTile"], p["releaseUseTile"], p["tileInteractAttempted"], p["tileInteractionHappened"]),
              "mrr", int(p["mouseRightRelease"]), "anim", (p["itemAnimation"], p["itemTime"]), "held", p["heldType"], "mouse", p["mouseItem"][:2],
              "rngd", (r["rng"]["UpdatePlayers"]["index"] - prng) % 55,
              {SHORT.get(k, k): c[k] - prev[k] for k in NAMES if c[k] != prev[k] and k not in ("LookForTileInteractions", "UpdateReleaseUseTile", "ManageRightClick", "DropItemCheck")},
              "".join(k[0] for k in ("LookForTileInteractions", "TileInteractionsMouseOver", "UpdateReleaseUseTile", "DropItemCheck") if c[k] != prev[k]),
              [t[:4] + t[6:9] for t in r["tilesChanged"]],
              [b for b in zip(p["buffType"], p["buffTime"]) if b[0]], "zones", "".join(str(int(p[z])) for z in ("ZoneWaterCandle", "ZonePeaceCandle", "ZoneShadowCandle")),
              "cnt", [(x["WaterCandleCount"], x["PeaceCandleCount"], x["ShadowCandleCount"]) for x in r["draws"]], "items", len(r["items"]),
              "pos", [round(v, 2) for v in __import__("struct").unpack("<2f", __import__("struct").pack("<2I", *p["position"]))])
    prev = c; prng = r["rng"]["UpdatePlayers"]["index"]
