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
install_tilebatch(s); install_textures(s)
install_light(s, X0 - 4, Y0 - 4, 18, 40, lambda x, y: ((x % 7) / 8.0, (y % 5) / 8.0, ((x + y) % 3) / 4.0))
set_liquid_alpha(s, [1.0] + [0.0] * 14)
unstash(s, SL_WM); callreg(s, "draw", "Draw", [])
read_sources(s, "src", 3)
read_tilebatch(s, "tb", 0, 0, 0)

res, log = run_named("wf_smoke2", s)
for t, v in res:
    if t.startswith(("src", "tb")) and not ".s" in t[3:6] : print(t, v)
print(sum(1 for t,v in res if t.startswith("tb.s")))
