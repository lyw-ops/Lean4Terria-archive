#!/usr/bin/env python3
"""Coverage summary of the vanilla traces (what the comparison actually exercised)."""
import json, glob, os, collections
HERE = os.path.dirname(os.path.abspath(__file__))
src, tex, stack, eff, lights = collections.Counter(), collections.Counter(), collections.Counter(), collections.Counter(), 0
sprites = shimmer = scenes = 0
for p in sorted(glob.glob(os.path.join(HERE, "..", "traces", "*.json"))):
    d = json.load(open(p))
    if not d.get("format", "").startswith("lean4terria-waterfall-trace"): continue
    scenes += 1
    for s in d["sources"]: src[s["type"]] += 1
    for b in d["batches"]:
        tex[b["texture"]] += len(b["sprites"]); stack[b["LayerStack"]] += 1
        for s in b["sprites"]:
            eff[s["Effects"]] += 1; sprites += 1
            if b["texture"] == 25: shimmer += 1
    lights += len(d["lights"])
print("draw scenes", scenes, "sprites", sprites, "shimmer sprites (geometry only)", shimmer, "lights", lights)
print("source types", dict(sorted(src.items())))
print("sprites per texture", dict(sorted(tex.items())))
print("batches per layer stack", dict(sorted(stack.items())))
print("effects", dict(sorted(eff.items())))
