"""Find surface water pools in the seed42 copy (read-only parse with tools/wld_probe.py)."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "tools"))
import wld_probe as W
data = open("work/seed42_liquid.wld", "rb").read()
r = W.R(data); fh = W.parse_file_header(r); r.p = fh["section_offsets_raw"][0]
wh, _ = W.parse_world_header(r); X, Y = wh["maxTilesX"], wh["maxTilesY"]
r.p = fh["section_offsets_raw"][1]; t, _ = W.parse_tiles(r, X, Y, fh["frame_important"])
print("world", X, Y, "spawn", wh.get("spawnTileX"), wh.get("spawnTileY"), "surface", wh.get("worldSurface"))
# water cells (liquid_type 1) between x 1700..2500, y 200..420
pools = {}
for x in range(1700, 2500):
    for y in range(200, 420):
        i = x * Y + y
        if t.liquid[i] and t.liquid_type[i] == 1:
            pools.setdefault(x // 20, []).append((x, y, t.liquid[i]))
for k, v in sorted(pools.items()):
    xs = [a for a, _, _ in v]; ys = [b for _, b, _ in v]
    print("x %d-%d y %d-%d cells %d" % (min(xs), max(xs), min(ys), max(ys), len(v)))
def show(x0, x1, y0, y1):
    for y in range(y0, y1 + 1):
        row = ""
        for x in range(x0, x1 + 1):
            i = x * Y + y
            if t.type[i] != W.NO_TILE and not (t.flags[i] & W.F_INACTIVE):
                row += "#" if t.brick[i] == 0 else "/"
            elif t.liquid[i]: row += "w" if t.liquid[i] == 255 else "~"
            else: row += "."
        print("%4d %s" % (y, row))
if len(sys.argv) > 1: show(*map(int, sys.argv[1:5]))
