#!/usr/bin/env python3
"""For every frame of work/cap_*.json: number of UpdatePlayers draws, and for each world item spawned in that frame the
draw offsets k such that Next(-30,31)*0.1f, Next(-40,-15)*0.1f at samples k, k+1 equal its spawn velocity bits.
-> work/rng_analysis.json (and a printed table of the pick-phase frames that do more than the idle draws)"""
import json, glob, os, struct
from rngreplay import URand
MAXI = 2147483647
def seed_state(v):
    v = abs(v) if v != -2147483648 else MAXI
    sa = [0] * 56; mj = 161803398 - v; sa[55] = mj; mk = 1
    for i in range(1, 55):
        ii = (21 * i) % 55; sa[ii] = mk; mk = mj - mk
        if mk < 0: mk += MAXI
        mj = sa[ii]
    for _ in range(4):
        for i in range(1, 56):
            sa[i] -= sa[1 + (i + 30) % 55]
            if sa[i] < 0: sa[i] += MAXI
    return sa
f32 = lambda x: struct.unpack("<f", struct.pack("<f", x))[0]
bits = lambda x: "0x%08x" % struct.unpack("<I", struct.pack("<f", x))[0]
def main():
    out = {}
    for p in sorted(glob.glob("work/cap_*.json")):
        n = os.path.basename(p)[4:-5]; c = json.load(open(p))
        st0 = seed_state(c["world_seed"]); assert st0 == c["players_stream_state_start"], "start state is not seed(worldSeed)"
        r = URand(st0, 0); prev_items = set(); rows = []
        for t in c["ticks"]:
            before = URand(r.seed, r.inext); nd = t["rng_draws_players_stage"]
            samples = []
            for _ in range(nd): samples.append(r.internal())
            assert r.seed == t["players_stream_state_after"], (n, t["t"])
            new = [x for x in t["world_items_after_players"] if x[0] not in prev_items]
            prev_items = {x[0] for x in t["world_items_after_players"]}
            spawns = []
            for slot, typ, stack in new:
                w = t["world_item_slots"][str(slot)]
                # velocity before UpdateWorld_Items is not recorded; snapshot is after Players stage -> spawn velocity
                vb = w["velocity_bits"]
                ks = []
                for k in range(nd - 1):
                    vx = f32((int(samples[k] * 4.656612875245797e-10 * 61) - 30) * f32(0.1)); vy = f32((int(samples[k + 1] * 4.656612875245797e-10 * 25) - 40) * f32(0.1))
                    if [bits(vx), bits(vy)] == vb: ks.append(k)
                spawns.append(dict(slot=slot, type=typ, stack=stack, pos_bits=w["position_bits"], pos=w["position"], vel_bits=vb, draw_offsets=ks))
            rows.append(dict(t=t["t"], phase=t["phase"], draws=nd, itemAnimation=t["itemAnimation"], itemTime=t["itemTime"],
                             tiles_changed=t["tiles_changed"], spawns=spawns, hit=t["hit_tile"][0]))
        out[n] = dict(world_seed=c["world_seed"], frames=rows)
    json.dump(out, open("work/rng_analysis.json", "w"), indent=0)
    for n, d in out.items():
        print("==", n, "seed", d["world_seed"])
        base = {}
        for r in d["frames"]:
            base[r["draws"]] = base.get(r["draws"], 0) + 1
        print("   draws histogram", dict(sorted(base.items())))
        for r in d["frames"]:
            if r["phase"] in ("pick", "collect") and (r["draws"] > 3 or r["spawns"] or r["tiles_changed"]):
                print("   t%-3d draws %-3d anim %-2d time %-2d hit %s changed %d spawns %s" % (r["t"], r["draws"], r["itemAnimation"], r["itemTime"],
                      (r["hit"]["X"], r["hit"]["Y"], r["hit"]["damage"]), len(r["tiles_changed"]), [(s["type"], s["pos"], s["draw_offsets"]) for s in r["spawns"]]))

if __name__ == "__main__":
    main()
