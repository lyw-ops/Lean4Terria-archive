"""Capture every scenario from vanilla 1.4.5.8.  usage: python3 run_vanilla.py [name ...]"""
import sys, json, hashlib, os
from liquidlib import *
from scenarios import SCENARIOS

def net_seed(seed):
    """System.Random / UnifiedRandom seeding (Knuth subtractive), SeedArray[0..55]"""
    MBIG = 2147483647
    sub = MBIG if seed == -2147483648 else abs(seed)
    mj = 161803398 - sub
    sa = [0] * 56; sa[55] = mj; mk = 1
    for i in range(1, 55):
        ii = (21 * i) % 55; sa[ii] = mk; mk = mj - mk
        if mk < 0: mk += MBIG
        mj = sa[ii]
    for _ in range(4):
        for i in range(1, 56):
            sa[i] -= sa[1 + (i + 30) % 55]
            if sa[i] < 0: sa[i] += MBIG
    return sa

def draws(inext, a, b, cap=50000):
    seed = list(a)
    if seed == list(b): return 0, inext
    inextp = (inext + 21 - 1) % 55 + 1   # inextp = inext + 21 (mod 55, 1-based) as in System.Random
    for n in range(1, cap + 1):
        inext = inext + 1 if inext < 55 else 1
        inextp = inextp + 1 if inextp < 55 else 1
        r = seed[inext] - seed[inextp]
        if r == 2147483647: r -= 1
        if r < 0: r += 2147483647
        seed[inext] = r
        if seed == list(b): return n, inext
    return None, inext

def main(names):
    h0 = hashlib.sha256(open(WORLD, "rb").read()).hexdigest()
    summary = []
    for sc in SCENARIOS:
        if names and sc["name"] not in names: continue
        out = run_scenario(sc)
        f0 = out["frames"][0]["rng"]["seed"]
        out["rng_initial_is_fresh_world_seed"] = (f0 == net_seed(WORLD_SEED))
        inext, prev = 0, f0
        for fr in out["frames"]:
            n, inext = draws(inext, prev, fr["rng"]["seed"]); fr["rng"]["draws"] = n; prev = fr["rng"]["seed"]
        for fr in out["frames"][1:]: fr["rng"].pop("seed")
        secs = out.pop("host_seconds")
        write_outputs(out)
        out["host_seconds"] = secs
        last = out["frames"][-1]
        tot = sum(c[5] for c in last["cells"])
        line = "%-22s ticks=%3d host=%4.1fs rngFresh=%s draws=%d final numLiquid=%d buffer=%d liquidSum=%d" % (
            out["name"], out["params"]["ticks"], out["host_seconds"], out["rng_initial_is_fresh_world_seed"],
            sum(fr["rng"]["draws"] or 0 for fr in out["frames"]), last["statics"]["numLiquid"], len(last["buffer"]), tot)
        print(line, flush=True); summary.append(line)
    h1 = hashlib.sha256(open(WORLD, "rb").read()).hexdigest()
    assert h0 == h1, "world copy changed"
    print("world copy sha256 unchanged:", h0)

if __name__ == "__main__":
    main(sys.argv[1:])
