import sys
from wflib import *
s = CStream(); setup_native(s, [], 2040, 296)
X0, Y0 = 2000, 230
rows = ["..........",
        "..#....#..",
        "..#hh..#..",
        "..####.#..",
        "..........",
        "....r.....",
        ".........."]
liq  = ["..........",
        "..........",
        "...WW.....",
        "..........",
        "..........",
        "..........",
        ".........."]
build_wf(s, X0, Y0, rows, liq)
camera(s, X0 * 16.0 - 400, Y0 * 16.0 - 300, 800, 600, 1.0)
new_manager(s); find(s)
read_sources(s, "src", 6)
res, log = run_named("wf_smoke", s)
for t, v in res:
    if t.startswith("src"): print(t, v)
