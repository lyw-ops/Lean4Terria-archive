"""Where do the KillTile draws of a liquid-killed plant come from?  Each measurement starts from
Main.rand = new UnifiedRandom(seed) and reads SeedArray before/after each vanilla call; world items are listed
after the drop step.  Output: ../trace/killtile_<type>.json"""
import sys, os, json
sys.path.insert(0, "tools")
import wld_probe as W
from intlib import *
import rec

def plants(ttype, n, x0=2040, x1=2400):
    data = open(WORLD, "rb").read()
    r = W.R(data); fh = W.parse_file_header(r); r.p = fh["section_offsets_raw"][0]
    wh, _ = W.parse_world_header(r); X, Y = wh["maxTilesX"], wh["maxTilesY"]
    r.p = fh["section_offsets_raw"][1]; t, _ = W.parse_tiles(r, X, Y, fh["frame_important"])
    out = []
    for x in range(x0, x1):
        for y in range(250, 340):
            i = x * Y + y
            if t.type[i] == ttype and not t.liquid[i]:
                out.append((x, y, t.frame_x[i], t.frame_y[i]))
    return out[:n]

def measure(ttype, n_full=12, n_parts=6, seed0=5000):
    ps = plants(ttype, n_full + n_parts)
    s = IStream(); boot(s)
    plan = []
    for k, (x, y, fx, fy) in enumerate(ps[:n_full]):
        s.seedrand(seed0 + k); s.rng("a%d" % k)
        s.callm2s("c", "Terraria.WorldGen", "KillTile", [("i32", x), ("i32", y), ("bool", False), ("bool", False), ("bool", False)])
        s.rng("b%d" % k); s.items("i%d" % k)
        plan.append(("full", k, x, y, fx, fy))
    for k, (x, y, fx, fy) in enumerate(ps[n_full:n_full + n_parts]):
        j = 100 + k
        s.seedrand(seed0 + j); s.rng("p%d.0" % j)
        s.callm2s("c", "Terraria.WorldGen", "KillTile_PlaySounds", [("i32", x), ("i32", y), ("bool", False), ("tile", (x, y))])
        s.rng("p%d.1" % j)
        s.callm2s("dust", "Terraria.WorldGen", "KillTile_GetTileDustAmount", [("bool", False), ("tile", (x, y))], ret="i32")
        s.rng("p%d.2" % j)
        s.callm2s("c", "Terraria.WorldGen", "KillTile_MakeTileDust", [("i32", x), ("i32", y), ("tile", (x, y))])
        s.rng("p%d.3" % j)
        s.callm2s("c", "Terraria.WorldGen", "KillTile_DropItems", [("i32", x), ("i32", y), ("tile", (x, y)), ("bool", False)])
        s.rng("p%d.4" % j); s.items("i%d" % j)
        plan.append(("parts", j, x, y, fx, fy))
    data, log, ok = run_host(HOST, OSX, os.path.join(HERE, "work"), "trace_kt", s.end(), check=False)
    if not ok: raise SystemExit("\n".join(l for l in log.splitlines() if "xception" in l or l.strip().startswith("at "))[:3000])
    res = s.decode(data); by = {}
    for tag, v in res: by[tag] = v
    seed = lambda p: [by["%s.s%d" % (p, i)] for i in range(56)]
    out = []
    for kind, k, x, y, fx, fy in plan:
        if kind == "full":
            n, _ = rec.draws(0, seed("a%d" % k), seed("b%d" % k))
            out.append(dict(kind=kind, x=x, y=y, frame=[fx, fy], seed=seed0 + k, draws=n, items_after=by["i%d" % k][-3:]))
        else:
            cur, inext, parts = seed("p%d.0" % k), 0, []
            for st in range(1, 5):
                nxt = seed("p%d.%d" % (k, st)); d, inext = rec.draws(inext, cur, nxt); parts.append(d); cur = nxt
            out.append(dict(kind=kind, x=x, y=y, frame=[fx, fy], seed=seed0 + k, draws_PlaySounds=parts[0], draws_GetTileDustAmount=parts[1],
                            draws_MakeTileDust_once=parts[2], draws_DropItems=parts[3], items_after=by["i%d" % k][-3:]))
    return out

if __name__ == "__main__":
    t = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    out = measure(t)
    json.dump(out, open(os.path.join(HERE, "..", "trace", "killtile_%d.json" % t), "w"), indent=1)
    for o in out: print(o)
