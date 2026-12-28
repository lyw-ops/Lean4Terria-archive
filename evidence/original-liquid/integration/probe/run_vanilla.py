"""Capture the full-size fixtures from vanilla 1.4.5.8.  usage: run_vanilla.py [fixture ...] [--ticks N]"""
import sys, os, json, hashlib, time
from intlib import *
import rec

LOADER_SEED = 20261117
FIXTURES = {
    # no edit: the world-wide queue WaterCheck leaves after load
    "idle": dict(digs=[], ticks=120),
    # pond A (surface pond x 2013-2033, y 308-317): 3 x 4 chamber dug under its floor
    "pond_a_shaft": dict(digs=[(x, y) for y in range(318, 322) for x in range(2026, 2029)], ticks=300),
    # pond B (ledge pond x 2327-2342, y 321-325): a 7-block tunnel at y 324 dug from the cave (x 2322 is air)
    # into the pond (x 2330 holds water); plain dirt/stone cells with solid ground and no decoration resting on
    # them (y 322 was rejected: the KillTile there also removes a stalactite and dirt piles, see REPORT)
    # (digging (2329, 324) was rejected too: it supports a 2-tile stalagmite (165) at (2329, 322..323))
    "pond_b_breach": dict(digs=[(x, 324) for x in range(2323, 2329)] + [(2328, 323)], ticks=300),
    # rejected breach positions of pond B, kept as evidence of KillTile's own TileFrame cascade (not liquid code):
    # y 322 also removes a stalactite (165) and dirt piles (185); (2329, 324) supports a 2-tile stalagmite (165)
    "rejected_pond_b_y322": dict(digs=[(x, 322) for x in range(2329, 2321, -1)], ticks=300),
    "rejected_pond_b_y324": dict(digs=[(x, 324) for x in range(2323, 2330)], ticks=300),
    # lava bucket onto a surface meadow (short-grass plants 3 on grass 2, x 2060-2063, y 295; a 3 x 2 pile 187 east)
    "lava_meadow": dict(digs=[], pours=[(2061, 294, 1)], ticks=200),
    # lava and water poured on the same meadow: they meet on the grass (merge tiles, LiquidCheck) and burn plants
    "contact_meadow": dict(digs=[], pours=[(2061, 294, 1), (2056, 294, 0)], ticks=200),
    # grass block (2067, 296) removed under a plant (3) with vines (52) hanging below: PlantCheck / CheckVines
    # cascade of the edit's SquareTileFrame, on the player stream (adoptEditWithRandom)
    "edit_plant_vines": dict(digs=[], frame_edits=[(2067, 296)], ticks=100),
}
OUT = os.path.join(HERE, "..", "out")

def convert(res, loader_seed):
    by = {}
    for tag, v in res: by[tag] = v
    seq = []
    def rngarr(prefix): return [by["%s.s%d" % (prefix, k)] for k in range(56)]
    recs = [dict(tag="raw", cells=[list(c) for c in by["raw.cells"]])]
    l0 = rngarr("loader0.rng"); assert l0 == rec.net_seed(loader_seed), "loader stream not fresh"
    for st in ("quickwater", "watercheck1", "settle", "watercheck2", "edits"):
        r = dict(tag=st, cells=[list(c) for c in by[st + ".cells"]])
        if st + ".q" in by:
            r["queue"], r["buffer"] = by[st + ".q"]
            r["statics"] = [int(by["%s.st.%s" % (st, f)]) for _, f, _ in STATICS]
        if st == "settle": r["extra"] = by["settle.calls"]
        if st == "edits" and "player0.rng.s0" in by:
            r["draws"] = rec.draws(0, rngarr("player0.rng"), rngarr("player1.rng"))[0]
        if st == "watercheck2":
            n, _ = rec.draws(0, l0, rngarr("watercheck2.rng")); r["draws"] = n
        recs.append(r)
    p0 = rngarr("play0.rng"); assert p0 == rec.net_seed(42), "UpdateLiquid stream not fresh"
    prev, inext, t = p0, 0, 1
    while "t%d.cells" % t in by:
        cur = rngarr("t%d.rng" % t); n, inext = rec.draws(inext, prev, cur); prev = cur
        q, b = by["t%d.q" % t]
        recs.append(dict(tag="t%d" % t, cells=[list(c) for c in by["t%d.cells" % t]], queue=q, buffer=b,
                         statics=[int(by["t%d.st.%s" % (t, f)]) for _, f, _ in STATICS], draws=n))
        t += 1
    return recs

def main(argv):
    ticks = None
    if "--ticks" in argv:
        i = argv.index("--ticks"); ticks = int(argv[i + 1]); argv = argv[:i] + argv[i + 2:]
    names = argv or list(FIXTURES)
    os.makedirs(OUT, exist_ok=True)
    h0 = hashlib.sha256(open(WORLD, "rb").read()).hexdigest()
    for n in names:
        fx = FIXTURES[n]
        res, secs = run_fixture(n, fx["digs"], ticks or fx["ticks"], LOADER_SEED, None, fx.get("pours", ()), fx.get("frame_edits", ()))
        recs = convert(res, LOADER_SEED)
        path = os.path.join(OUT, n + ".vanilla.liq.gz")
        rec.write(path, recs)
        meta = dict(name=n, digs=fx["digs"], pours=fx.get("pours", []), frame_edits=fx.get("frame_edits", []), ticks=len(recs) - 6, loader_seed=LOADER_SEED, world_seed=42,
                    host_seconds=round(secs, 1), world_sha256=h0, loadv2_version_status=list(dict(res)["loadv2"]),
                    stage_cells={r["tag"]: len(r["cells"]) for r in recs if not r["tag"].startswith("t")},
                    settle_calls=next(r["extra"] for r in recs if r["tag"] == "settle"),
                    loader_draws=next(r["draws"] for r in recs if r["tag"] == "watercheck2"))
        json.dump(meta, open(os.path.join(OUT, n + ".vanilla.json"), "w"), indent=1)
        print(json.dumps(meta), flush=True)
    assert h0 == hashlib.sha256(open(WORLD, "rb").read()).hexdigest(), "world copy changed"
    print("world copy sha256 unchanged:", h0)

if __name__ == "__main__":
    main(sys.argv[1:])
