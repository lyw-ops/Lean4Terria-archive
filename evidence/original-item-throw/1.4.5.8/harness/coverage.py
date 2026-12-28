#!/usr/bin/env python3
"""What the captured frames exercise (vanilla side only). usage: coverage.py <set> ..."""
import json, os, sys, collections
HERE = os.path.dirname(os.path.abspath(__file__))
for s in sys.argv[1:]:
    d = json.load(open(os.path.join(HERE, "..", "results", s + ".cases.json")))
    c = collections.Counter()
    for k in d["cases"]:
        if k["excluded"]: c["excluded"] += 1; continue
        e, ctl, st = k["expect"], k["controls"], k["state"]
        # spawned rows: slot type stack prefix px py age vx vy wet grabDelay grabDelayPlayer enemyGrabDelay
        new = [] if len(k["compare"]) == 401 else [r for r in k["spawned"] if r[0] in k["compare"]]
        c["frames"] += 1
        if not k["gate"]: c["gate closed (animation/itemTime/reuseDelay)"] += 1
        if e["animationStarted"]: c["drop with animation"] += 1
        if st["mouse"][0] and not ctl["playerInventory"]: c["cursor item, inventory closed"] += 1
        if st["mouse"][0] and ctl["mouseRight"] and ctl["playerInventory"]: c["cursor + right click, inventory open"] += 1
        if st["selected"] == 58: c["selected = 58 (cursor override)"] += 1
        if ctl["controlThrow"] and not st["releaseThrow"]: c["Throw held (releaseThrow false)"] += 1
        if st["noThrow"] > 0: c["noThrow > 0"] += 1
        if ctl["drawingPlayerChat"]: c["chat open"] += 1
        if any(r[11] == 0 for r in new): c["overflow spawn (ownership 1)"] += 1
        if any(r[11] == 255 for r in new): c["grab delay for all players"] += 1
        if any(r[9] == 1 for r in new): c["spawn wet"] += 1
        if 400 in k["compare"] and any(r[0] == 400 for r in k["expectWorld"]): c["spawn in slot 400"] += 1
        if len(k["compare"]) == 401:
            before = {r[0]: r for r in k["world"]}; after = {r[0]: r for r in k["expectWorld"]}
            changed = [i for i in range(400) if before.get(i) != after.get(i)]
            c["full-world frames"] += 1
            if len(changed) > 1: c["emergency stacking changed other slots"] += 1
            if any(i in before and i in after and before[i][1] != after[i][1] and after[i][2] == 1 and before[i][1] in (71, 72, 73) for i in changed): c["coin promotion"] += 1
    print(s, dict(c))
