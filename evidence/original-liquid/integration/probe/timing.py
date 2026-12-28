"""Lean per-tick timing on the full-size fixtures: each fixture replayed RUNS times, the run with the lowest
median kept (the machine is shared with other sessions).  -> ../out/timing.json"""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "..", "out")
EXE = os.path.join(HERE, "..", "replay", ".lake", "build", "bin", "liquid-int")
RUNS = int(sys.argv[1]) if len(sys.argv) > 1 else 3
res = {}
for n in ("idle", "pond_a_shaft", "pond_b_breach", "lava_meadow", "contact_meadow"):
    meta = json.load(open(os.path.join(OUT, n + ".vanilla.json")))
    edits = ",".join(["d:%d:%d" % tuple(d) for d in meta["digs"]] + ["p:%d:%d:%d" % tuple(p) for p in meta.get("pours", [])])
    runs = []
    for k in range(RUNS):
        t = os.path.join(OUT, "timing_tmp.json")
        subprocess.run([EXE, os.path.join(HERE, "work", "seed42_full.wld"), str(meta["loader_seed"]), os.path.join(OUT, "timing_tmp.liq"), t,
                        str(meta["ticks"])] + ([edits] if edits else []), check=True)
        runs.append(json.load(open(t)))
    best = min(runs, key=lambda r: (r["tick_us_p95"], r["tick_us_median"]))
    res[n] = {k: best[k] for k in ("ticks", "tick_us_median", "tick_us_p95", "tick_us_max", "tick_us_mean", "decode_ms", "load_liquids_ms",
                                   "quickwater_ms", "watercheck1_ms", "settle_and_watercheck2_ms")}
    res[n]["all_runs_p95"] = [r["tick_us_p95"] for r in runs]
    print(n, res[n], flush=True)
for f in ("timing_tmp.json", "timing_tmp.liq"): os.remove(os.path.join(OUT, f))
json.dump(res, open(os.path.join(OUT, "timing.json"), "w"), indent=1)
