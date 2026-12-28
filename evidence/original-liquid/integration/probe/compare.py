"""Compare vanilla and Lean record streams stage by stage / tick by tick.
usage: compare.py [fixture ...]   (runs ../replay/.lake/build/bin/liquid-int; writes ../out/<f>.lean.liq, ../compare.log, ../compare.json)"""
import sys, os, json, subprocess
import rec
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "out")
EXE = os.path.join(HERE, "..", "replay", ".lake", "build", "bin", "liquid-int")
STATICS = ["numLiquid", "wetCounter", "stuckCount", "stuckAmount", "panicCounter", "numLiquidBuffer", "quickFall"]

def cell_diff(a, b):
    da = {(x, y): v for x, y, v in a}; db = {(x, y): v for x, y, v in b}
    for k in sorted(set(da) | set(db)):
        if da.get(k) != db.get(k):
            u = lambda v: None if v is None else rec.unpack(v)
            return "(%d,%d) vanilla %s lean %s" % (k[0], k[1], u(da.get(k)), u(db.get(k)))
    return None

def first_diff(v, l):
    if v["tag"] != l["tag"]: return "tag", "%s vs %s" % (v["tag"], l["tag"])
    d = cell_diff(v["cells"], l["cells"])
    if d: return "cells", d + " (changed cells %d vs %d)" % (len(v["cells"]), len(l["cells"]))
    if v["queue"] is not None and v["queue"] != l["queue"]:
        q, p = v["queue"], l["queue"]
        n = next((i for i in range(0, min(len(q), len(p)), 4) if q[i:i + 4] != p[i:i + 4]), min(len(q), len(p)))
        return "queue", "slot %d: vanilla %s lean %s (len %d vs %d)" % (n // 4, q[n:n + 4], p[n:n + 4], len(q) // 4, len(p) // 4)
    if v["buffer"] is not None and v["buffer"] != l["buffer"]:
        q, p = v["buffer"], l["buffer"]
        n = next((i for i in range(0, min(len(q), len(p)), 2) if q[i:i + 2] != p[i:i + 2]), min(len(q), len(p)))
        return "buffer", "slot %d: vanilla %s lean %s (len %d vs %d)" % (n // 2, q[n:n + 2], p[n:n + 2], len(q) // 2, len(p) // 2)
    if v["statics"] and v["statics"] != l["statics"]:
        return "statics", ", ".join("%s %s/%s" % (k, a, b) for k, a, b in zip(STATICS, v["statics"], l["statics"]) if a != b)
    if v["draws"] >= 0 and v["draws"] != l["draws"]: return "rng", "draws vanilla %d lean %d" % (v["draws"], l["draws"])
    if v["extra"] >= 0 and v["extra"] != l["extra"]: return "extra", "vanilla %d lean %d" % (v["extra"], l["extra"])
    return None

def compare(name, ticks=None):
    meta = json.load(open(os.path.join(OUT, name + ".vanilla.json")))
    ticks = ticks or meta["ticks"]
    lout, tout = os.path.join(OUT, name + ".lean.liq"), os.path.join(OUT, name + ".lean-timing.json")
    digs = ",".join(["d:%d:%d" % (x, y) for x, y in meta["digs"]] + ["p:%d:%d:%d" % tuple(p) for p in meta.get("pours", [])] + ["f:%d:%d" % tuple(f) for f in meta.get("frame_edits", [])])
    subprocess.run([EXE, os.path.join(HERE, "work", "seed42_full.wld"), str(meta["loader_seed"]), lout, tout, str(ticks)] + ([digs] if digs else []), check=True)
    van = rec.read(os.path.join(OUT, name + ".vanilla.liq.gz")); lean = rec.read(lout)
    timing = json.load(open(tout))
    res = dict(name=name, ticks=ticks, timing=timing, records=len(van))
    cells = slots = 0
    for v, l in zip(van, lean):
        d = first_diff(v, l)
        if d:
            res.update(match=False, first_divergence=dict(tag=v["tag"], field=d[0], detail=d[1])); break
        cells += len(v["cells"]); slots += len(v["queue"] or []) // 4 + len(v["buffer"] or []) // 2
    else:
        res.update(match=len(van) == len(lean))
        if len(van) != len(lean): res["first_divergence"] = dict(tag="end", field="records", detail="%d vs %d" % (len(van), len(lean)))
    res.update(cells_compared=cells, queue_and_buffer_slots_compared=slots,
               stage_cells={r["tag"]: len(r["cells"]) for r in van if not r["tag"].startswith("t")},
               tick_changed_cells=sum(len(r["cells"]) for r in van if r["tag"].startswith("t")),
               rng_draws_play=sum(max(r["draws"], 0) for r in van if r["tag"].startswith("t")),
               max_queue=max((len(r["queue"]) // 4 for r in van if r["queue"] is not None), default=0),
               max_buffer=max((len(r["buffer"]) // 2 for r in van if r["buffer"] is not None), default=0))
    return res

def main(names):
    names = names or [n[:-len(".vanilla.json")] for n in sorted(os.listdir(OUT)) if n.endswith(".vanilla.json")]
    rows = [compare(n) for n in names]
    lines = []
    for r in rows:
        t = r["timing"]
        head = "MATCH  " if r["match"] else "DIVERGE"
        lines.append("%s %-14s records %3d  cells %7d  queue/buffer slots %8d  tick cells %6d  maxQ %5d  maxBuf %5d  play draws %3d" % (
            head, r["name"], r["records"], r["cells_compared"], r["queue_and_buffer_slots_compared"], r["tick_changed_cells"],
            r["max_queue"], r["max_buffer"], r["rng_draws_play"]))
        if not r["match"]:
            fd = r["first_divergence"]; lines.append("        first divergence at %s [%s] %s" % (fd["tag"], fd["field"], fd["detail"]))
        lines.append("        Lean: decode %d ms, load liquids %d ms (settle %d calls, %d loader draws), tick median %d us p95 %d us max %d us, overlay %d" % (
            t["decode_ms"], t["load_liquids_ms"], t["settle_calls"], t["loader_draws"], t["tick_us_median"], t["tick_us_p95"], t["tick_us_max"], t["overlay_cells_end"]))
        if t["unsupported"]: lines.append("        unported branches hit: %s" % "; ".join(t["unsupported"][:5]))
    print("\n".join(lines))
    open(os.path.join(OUT, "..", "compare.log"), "w").write("\n".join(lines) + "\n")
    json.dump(rows, open(os.path.join(OUT, "..", "compare.json"), "w"), indent=1)

if __name__ == "__main__":
    main(sys.argv[1:])
