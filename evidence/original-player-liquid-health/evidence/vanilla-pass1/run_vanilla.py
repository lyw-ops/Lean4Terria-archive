"""usage: run_vanilla.py [name ...] -> ../out/vanilla/NAME.json"""
import os, sys, json, time
from hlib import run
from scen import SCENARIOS
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "out", "vanilla"); os.makedirs(OUT, exist_ok=True)
for n in sys.argv[1:] or list(SCENARIOS):
    t = time.time(); o = run(SCENARIOS[n]); json.dump(o, open(os.path.join(OUT, n + ".json"), "w"))
    fr = o["frames"]; d = next((f["t"] for f in fr if f["player"]["dead"]), None)
    print("%-20s %5d frames  min breath %3d  life %3d -> %3d  death t%s  %.1fs" % (n, len(fr), min(f["player"]["breath"] for f in fr),
          fr[0]["player"]["statLife"], fr[-1]["player"]["statLife"], d, time.time() - t), flush=True)
