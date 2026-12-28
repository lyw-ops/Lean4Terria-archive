#!/usr/bin/env python3
"""Captured vanilla runs (../results/<set>/*.json) -> one replay case per frame (../results/<set>.cases.json).
Inputs come from the snapshot before the frame (player state, cursor, world items) and from the frame's controls.
The expected values are the snapshot after the player phase of that frame.
usage: gen_cases.py <set>    (set = dev | blind)"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))

def inv58(inv):  return [s for s in inv if s[0] < 58]
def item_row(i): return [i["slot"], i["type"], i["stack"], i["prefix"], i["position"][0], i["position"][1], i["timeSinceItemSpawned"]]
def full_row(i):
    return item_row(i) + [i["velocity"][0], i["velocity"][1], int(i["wet"]), i["grabDelayTime"], i["grabDelayPlayer"], i["enemyGrabDelayTime"]]

def cases_for(o):
    sc = o["scenario"]; out = []
    world_mode = "worldBefore" in o
    prev = o["initial"]; prev_items = o["initial"]["items"]
    for n, fr in enumerate(o["frames"], 1):
        f = sc["frames"][n - 1]; p = prev["player"]; a = fr["player"]
        if world_mode and n == 1:
            world = [item_row(i) for i in o["worldBefore"] if i["active"] and i["slot"] < 400]
            expect_world = [item_row(i) for i in o["worldAfterThrow"] if i["active"]]
            compare = list(range(401))
        else:
            world = [item_row(i) for i in prev_items if i["active"] and i["slot"] < 400]
            expect_world = [item_row(i) for i in fr["afterPlayer"] if i["active"]]
            before = {i["slot"]: i for i in prev_items}
            # slots whose item is new this player phase (pickups and magnet pulls of older items are OriginalItems.grab's domain)
            compare = [i["slot"] for i in fr["afterPlayer"] if i["active"] and (not before[i["slot"]]["active"]
                       or i["timeSinceItemSpawned"] < before[i["slot"]]["timeSinceItemSpawned"] or i["type"] != before[i["slot"]]["type"])]
            if world_mode: world = None                  # later frames of a full-world run: untracked slots unknown
        if world is None: break
        rng = None
        if "seed" in f: rng = dict(seed=f["seed"], direct=bool(f.get("direct")))
        held = [s[1] for s in prev["inventory"] if s[0] < 58] + [prev["mouse"][0]]
        out.append(dict(
            # item 3822 (Defender Medal) is deleted from the inventory by Player.Update itself, with no input
            # (harness/medal_control.py), so frames that hold one are not a drop observation
            excluded="3822 removed by Player.Update" if 3822 in held else "",
            scenario=sc["name"], frame=n, liquids=sc.get("liquids", []),
            gate=p["itemAnimation"] == 0 and p["itemTime"] == 0 and p["reuseDelay"] == 0,
            controls=dict(controlThrow=bool(a["controlThrow"]), playerInventory=bool(f.get("inventory", False)),
                          drawingPlayerChat=bool(f.get("chat", False)), mouseRight=bool(f.get("mouseRight", False)),
                          mouseRightRelease=bool(f.get("mouseRightRelease", not f.get("mouseRight", False))),
                          mouseInterface=bool(f.get("mouseInterface", False))),
            state=dict(inventory=inv58(prev["inventory"]), mouse=prev["mouse"], selected=prev["selected"],
                       releaseThrow=bool(p["releaseThrow"]), noThrow=p["noThrow"]),
            body=dict(position=p["position"], velocity=p["velocity"], width=p["width"], height=p["height"]),
            direction=p["direction"], world=world, rng=rng,
            expect=dict(inventory=inv58(fr["inventory"]), mouse=fr["mouse"], noThrow=a["noThrow"], releaseThrow=bool(a["releaseThrow"]),
                        mouseRightRelease=bool(fr["mouseRightRelease"]),
                        animationStarted=a["itemAnimation"] == 9 and a["itemAnimationMax"] == 10 and p["itemAnimation"] == 0,
                        delayUseItem=bool(a["delayUseItem"]), controlUseItem=bool(a["controlUseItem"])),
            compare=compare, expectWorld=expect_world,
            spawned=[full_row(i) for i in fr["afterPlayer"] if i["active"]],
            # Player.GrabItems later in the same player phase took these (composed with OriginalItems.store in the check)
            pickedUp=[] if world_mode else [[b["type"], b["stack"], b["prefix"]] for b in prev_items for a2 in fr["afterPlayer"]
                                            if a2["slot"] == b["slot"] and b["active"] and not a2["active"]]))
        prev = fr; prev_items = fr["afterItems"]
    return out

def delay_timeline(o):
    """frames of a single tracked drop: (frame, grabDelay after player, age, active, velocity bits before/after player)"""
    rows = []; before = o["initial"]["items"][0]
    for n, fr in enumerate(o["frames"], 1):
        ap, ai = fr["afterPlayer"][0], fr["afterItems"][0]
        rows.append([n, int(ap["active"]), ap["grabDelayTime"], ai["grabDelayTime"], ap["timeSinceItemSpawned"], ai["timeSinceItemSpawned"],
                     before["velocity"][0], before["velocity"][1], ap["velocity"][0], ap["velocity"][1], int(ap["beingGrabbed"]),
                     len([s for s in fr["inventory"] if s[0] < 58])])
        before = ai
    return rows

if __name__ == "__main__":
    sset = sys.argv[1]
    d = os.path.join(HERE, "..", "results", sset)
    cases, timelines = [], {}
    for fn in sorted(os.listdir(d)):
        if not fn.endswith(".json"): continue
        o = json.load(open(os.path.join(d, fn)))
        cases += cases_for(o)
        if o["scenario"]["name"].startswith("pickup_delay"): timelines[o["scenario"]["name"]] = delay_timeline(o)
    json.dump(dict(cases=cases, timelines=timelines), open(os.path.join(HERE, "..", "results", sset + ".cases.json"), "w"))
    print(sset, "cases", len(cases), "gated", sum(c["gate"] for c in cases), "timelines", list(timelines))
