"""Replay every vanilla capture in out/ with the Lean draft and report the first divergence per scenario.

usage: python3 compare.py [name ...]      (expects ../draft/.lake/build/bin/liquid-replay; run `lake build` in ../draft)
writes: out/<name>.lean.json, compare.log, compare.json
"""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
EXE = os.path.join(HERE, "..", "draft", ".lake", "build", "bin", "liquid-replay")
STATICS = ["numLiquid", "wetCounter", "stuckCount", "stuckAmount", "panicCounter", "quickFall", "numLiquidBuffer"]
CELL = ["x", "y", "type", "flags", "slope", "liquid", "liquidType", "skip|chk<<1"]
PLACE_DRAWS = {"water_lava_contact": 2, "water_honey_contact": 2}   # merge-tile RNG draws (Liquid.createMergeTile); measured, not derived


def cellmap(cells):
    return {(c[0], c[1]): c for c in cells}


def first_diff(v, l):
    if v["queue"] != l["queue"]:
        n = next((i for i, (a, b) in enumerate(zip(v["queue"], l["queue"])) if a != b), min(len(v["queue"]), len(l["queue"])))
        return "queue", "slot %d: vanilla %s lean %s (len %d vs %d)" % (
            n, v["queue"][n] if n < len(v["queue"]) else None, l["queue"][n] if n < len(l["queue"]) else None,
            len(v["queue"]), len(l["queue"]))
    if v["buffer"] != l["buffer"]:
        return "buffer", "vanilla %s lean %s" % (v["buffer"][:6], l["buffer"][:6])
    vc, lc = cellmap(v["cells"]), cellmap(l["cells"])
    for k in sorted(set(vc) | set(lc), key=lambda k: (k[1], k[0])):
        a, b = vc.get(k), lc.get(k)
        if a != b:
            if a and b:
                fs = [CELL[i] for i in range(2, 8) if a[i] != b[i]]
                return "cell", "(%d,%d) %s: vanilla %s lean %s" % (k[0], k[1], ",".join(fs), a[2:], b[2:])
            return "cell", "(%d,%d): vanilla %s lean %s" % (k[0], k[1], a and a[2:], b and b[2:])
    for s in STATICS:
        if v["statics"][s] != l["statics"][s]:
            return "statics", "%s: vanilla %s lean %s" % (s, v["statics"][s], l["statics"][s])
    if (v["rng"]["draws"] or 0) != l["draws"]:
        return "rng", "draws: vanilla %s lean %s" % (v["rng"]["draws"], l["draws"])
    return None


def compare(name):
    vpath = os.path.join(OUT, name + ".json")
    lpath = os.path.join(OUT, name + ".lean.json")
    args = [EXE, vpath, lpath] + ([str(PLACE_DRAWS[name])] if name in PLACE_DRAWS else [])
    subprocess.run(args, check=True)
    van = json.load(open(vpath)); lean = json.load(open(lpath))["frames"]
    res = dict(name=name, note=van["note"], ticks=len(van["frames"]) - 1, params=van["params"])
    cells = qslots = 0
    unsupported = []
    for v, l in zip(van["frames"], lean):
        unsupported += ["t%d %s" % (l["tick"], u) for u in l["unsupported"]]
        d = first_diff(v, l)
        if d:
            res.update(match=False, first_divergence=dict(tick=v["tick"], field=d[0], detail=d[1]))
            break
        cells += len(v["cells"]); qslots += len(v["queue"])
    else:
        res.update(match=True)
    res.update(frames_matched=(res["first_divergence"]["tick"] if not res["match"] else len(van["frames"])),
               cells_compared=cells, queue_slots_compared=qslots, unsupported=unsupported[:10],
               liquid_total_vanilla=[sum(c[5] for c in van["frames"][0]["cells"]), sum(c[5] for c in van["frames"][-1]["cells"])],
               rng_draws_vanilla=sum(f["rng"]["draws"] or 0 for f in van["frames"]))
    return res


def main(names):
    names = names or sorted(f[:-5] for f in os.listdir(OUT) if f.endswith(".json") and not f.endswith(".lean.json"))
    from scenarios import SCENARIOS
    order = [s["name"] for s in SCENARIOS]
    names.sort(key=lambda n: order.index(n) if n in order else 999)
    rows = [compare(n) for n in names]
    lines = []
    for r in rows:
        if r["match"]:
            lines.append("MATCH  %-22s ticks %3d  frames %3d/%3d  cells %6d  queue slots %5d  rng draws %3d  liquid %d->%d" % (
                r["name"], r["ticks"], r["frames_matched"], r["ticks"] + 1, r["cells_compared"], r["queue_slots_compared"],
                r["rng_draws_vanilla"], *r["liquid_total_vanilla"]))
        else:
            fd = r["first_divergence"]
            lines.append("DIVERGE %-21s ticks %3d  first divergence at tick %d [%s] %s" % (r["name"], r["ticks"], fd["tick"], fd["field"], fd["detail"]))
        if r["unsupported"]:
            lines.append("        unported branches hit: %s" % "; ".join(r["unsupported"]))
    print("\n".join(lines))
    with open(os.path.join(HERE, "compare.log"), "w") as f: f.write("\n".join(lines) + "\n")
    with open(os.path.join(HERE, "compare.json"), "w") as f: json.dump(rows, f, indent=1)


if __name__ == "__main__":
    main(sys.argv[1:])
