"""Run bucket scenarios on the vanilla probe: out/NAME.vanilla.json.   usage: run_vanilla.py [name ...]"""
import os, sys, json, time
from blib import run_scenario
from scenarios import SCENARIOS
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "out")
os.makedirs(OUT, exist_ok=True)
names = sys.argv[1:] or list(SCENARIOS)
for n in names:
    t = time.time()
    out = run_scenario(SCENARIOS[n])
    json.dump(out, open(os.path.join(OUT, n + ".vanilla.json"), "w"))
    print("%-22s %3d frames  host %.1fs" % (n, len(out["frames"]), time.time() - t), flush=True)
