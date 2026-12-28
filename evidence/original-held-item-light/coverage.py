"""Summarise what a native run exercised (read-only): usage coverage.py <run-dir>"""
import collections, json, sys
from pathlib import Path
run = Path(sys.argv[1])
index = json.loads((run / "native.json").read_text())
created, observed, deaths, lit, items, bounds = (collections.Counter() for _ in range(6))
gravity = collections.Counter()
for name in index["scenarios"]:
    data = json.loads((run / "native" / f"{name}.json").read_text())
    ticks, rows = data["scenario"]["ticks"], data["rows"]
    previous = {}
    for t, r in zip(ticks, rows):
        items[t["item"]] += 1
        now = {d["slot"]: d for d in r["emit"]["dusts"]}
        for slot, d in now.items():
            if slot not in previous:
                created[d["type"]] += 1
                gravity[(d["type"], d["noGravity"])] += 1
                bounds[(t["item"], "swing" if t["itemAnimation"] > 0 else "idle", t["direction"])] += 1
        if r["update"]:
            after = {d["slot"]: d for d in r["update"]["dusts"]}
            for slot, d in now.items():
                observed[d["type"]] += 1
                if slot not in after:
                    deaths[d["type"]] += 1
            for l in r["update"]["lights"]:
                lit[l["kind"] + str(l.get("torch", ""))] += 1
            previous = after
        else:
            previous = now
print("calls per item:", dict(sorted(items.items())))
print("dust created per type:", dict(sorted(created.items())))
print("created (type, noGravity):", dict(sorted(gravity.items())))
print("UpdateDust steps per type:", dict(sorted(observed.items())))
print("UpdateDust deaths per type:", dict(sorted(deaths.items())))
print("UpdateDust light calls (kind+torch):", dict(sorted(lit.items())))
print("created per (item, state, direction):", len(bounds), "combinations")
