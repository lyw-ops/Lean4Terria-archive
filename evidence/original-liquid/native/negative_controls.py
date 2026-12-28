"""Negative controls: perturb the Lean replay input in known ways and check that compare finds a divergence.
usage: python3 negative_controls.py      writes out/neg/*.json and negative_controls.log"""
import json, os, subprocess, copy
from compare import EXE, OUT, first_diff

NEG = os.path.join(OUT, "neg"); os.makedirs(NEG, exist_ok=True)


def replay(van, tag, mutate, place_draws=None):
    v2 = copy.deepcopy(van); mutate(v2)
    vin, lout = os.path.join(NEG, tag + ".in.json"), os.path.join(NEG, tag + ".lean.json")
    json.dump(v2, open(vin, "w"))
    subprocess.run([EXE, vin, lout] + ([str(place_draws)] if place_draws is not None else []), check=True)
    lean = json.load(open(lout))["frames"]
    for v, l in zip(van["frames"], lean):
        d = first_diff(v, l)
        if d: return "tick %d [%s] %s" % (v["tick"], d[0], d[1])
    return None


def load(n): return json.load(open(os.path.join(OUT, n + ".json")))


def clear_flags(v):
    for c in v["pre"]: c[7] = 0


def other_order(src):
    def f(v): v["seed_order"] = load(src)["seed_order"]
    return f


CONTROLS = [
    ("contact_no_merge_draws", "water_lava_contact", lambda v: None, 0,
     "merge tile placed without the 2 UpdateLiquid-stream draws vanilla takes"),
    ("real_channel_flags_cleared", "real_pond_channel", clear_flags, None,
     "load-time checkingLiquid / skipLiquid flags dropped from the initial state"),
    ("dam_break_reverse_order", "dam_break", other_order("dam_break_reverse"), None,
     "dam_break replayed with the reverse AddWater seeding order"),
]

lines = []
for tag, src, mut, pd, why in CONTROLS:
    d = replay(load(src), tag, mut, pd)
    lines.append("%s %-26s vs %-20s (%s): %s" % ("DETECTED" if d else "MISSED  ", tag, src, why, d or "no divergence"))
print("\n".join(lines))
open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "negative_controls.log"), "w").write("\n".join(lines) + "\n")
