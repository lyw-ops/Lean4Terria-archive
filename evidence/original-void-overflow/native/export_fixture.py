#!/usr/bin/env python3
"""Flatten work/case_*.json into the GrabItems / direct-PickupItem steps the Lean draft replays -> ../draft/fixture/steps.json
Each step: the vanilla state right before Player.GrabItems (pre snapshot; latch = IsVoidVaultEnabled after Update for frames,
the stale latch for direct PickupItem calls), and the vanilla state right after it (post snapshot)."""
import json, glob, os
info = {int(k): v for k, v in json.load(open("work/item_info.json")).items()}
def traits(t):
    d = info[t]
    return dict(maxStack=d["maxStack"], hasUseStyle=d["useStyle"] != 0, fitsAmmoSlot=d["FitsAmmoSlot"], canFillEmptyAmmoSlot=d["CanFillEmptyAmmoSlot"],
                ammoPickup=d["ammo"] > 0 and not d["notAmmo"], questItem=d["questItem"], onlyNeedOne=d["OnlyNeedOneInInventory"])
def slots(lst, n, favs, prefixes=None):
    out = []
    for e in lst:
        k, t, st = e[0], e[1], e[2]
        if k >= n: continue
        pr = e[3] if len(e) > 3 and isinstance(e[3], int) else 0
        for x in e[3:]:
            if isinstance(x, str) and x.startswith("prefix="): pr = int(x[7:])
        fav = ("fav" in e[3:]) or (favs.get(k) == t)
        out.append([k, t, st, pr, fav])
    return out
def drop(snap, active, i=0):
    if not active: return None
    w = snap["w%d" % i]; it = next(x for x in snap["world_items"] if x[0] == i)
    return dict(type=it[1], stack=it[2], pos=[int(b, 16) for b in w["position_bits"]], vel=[int(b, 16) for b in w["velocity_bits"]],
                width=w["width"], height=w["height"], beingGrabbed=w["beingGrabbed"], prefix=w["inner"]["prefix"],
                uniqueStack=w["inner"]["uniqueStack"], favorited=w["inner"]["favorited"])
steps, types = [], set()
for path in sorted(glob.glob("work/case_*.json")):
    c = json.load(open(path))
    favs = {int(k): v[0] for k, v in c["setup"]["inventory"].items() if len(v) > 2 and v[2]}
    for t in c["ticks"]:
        cols = []
        if "direct_pickup" in t: cols.append(("direct", t["direct_pickup"]["pre"], t["direct_pickup"]["post"], t["direct_pickup"]["pre"]["IsVoidVaultEnabled"]))
        cols.append(("tick", t["pre"], t["post"], t["post"]["IsVoidVaultEnabled"]))
        for kind, pre, post, latch in cols:
            watch = t.get("watched_world_items", [0])
            act = [x for x in pre["world_items"] if x[0] in watch]
            if not act: continue                       # GrabItems has nothing to do on this frame
            p = post["player"]
            st = dict(case=c["case"], t=t["t"], kind=kind, latch=latch,
                      body=dict(pos=[int(b, 16) for b in p["position_bits"]], vel=[int(b, 16) for b in p["velocity_bits"]], width=p["width"], height=p["height"]),
                      carried=slots(pre["inventory"], 58, favs), vault=slots(pre["bank4"], 40, {}),
                      drops=[drop(pre, any(x[0] == i for x in pre["world_items"]), i) for i in watch],
                      expect=dict(carried=slots(post["inventory"], 58, favs), vault=slots(post["bank4"], 40, {}),
                                  drops=[drop(post, any(x[0] == i for x in post["world_items"]), i) for i in watch]),
                      native_itemspace_before_update=[pre["w%d" % i]["ItemSpace"] for i in watch] if kind == "tick" else None)
            # ItemSpace in the pre column is computed before Update re-latched; keep it only as a note
            for e in st["carried"] + st["vault"] + st["expect"]["carried"] + st["expect"]["vault"]: types.add(e[1])
            for d in st["drops"]:
                if d: types.add(d["type"])
            steps.append(st)
os.makedirs("../draft/fixture", exist_ok=True)
json.dump(dict(source="native/work/case_*.json (vanilla 1.4.5.8)", traits={str(t): traits(t) for t in sorted(types)}, steps=steps),
          open("../draft/fixture/steps.json", "w"))
print(len(steps), "steps,", len(types), "item types")
