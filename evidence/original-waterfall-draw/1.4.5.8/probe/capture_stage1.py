"""Stage-1 vanilla evidence: FindWaterfalls source list + Draw() TileBatch counts for private sky fixtures (seed42 copy)."""
import json
from wflib import *
SCENES = {
 "halfbrick_rain": (["..........","..#....#..","..#hh..#..","..####.#..","..........","....r.....",".........."],
                    ["..........","..........","...WW.....","..........","..........","..........",".........."]),
 "spill_kinds":   (["................","..h..h..h..h....","................","..s..z..c.......","................"],
                    [".W..L..H..S.....","................","................","................","................"]),
 "stale_type":    (["..........","...h......","..........","..........",".........."],
                    ["..........","..W0......","..........","..........",".........."]),
}
out = {}
for name, (rows, liq) in SCENES.items():
    s = CStream(); setup_native(s, [], 2040, 296); X0, Y0 = 2000, 230
    build_wf(s, X0, Y0, rows, liq)
    camera(s, X0 * 16.0 - 400, Y0 * 16.0 - 300, 800, 600, 1.0)
    new_manager(s); find(s); read_sources(s, "src", 8)
    install_tilebatch(s); install_textures(s)
    install_light(s, X0 - 4, Y0 - 4, 26, 40, lambda x, y: ((x % 7) / 8.0, (y % 5) / 8.0, ((x + y) % 3) / 4.0))
    set_liquid_alpha(s, [1.0] + [0.0] * 14)
    unstash(s, SL_WM); callreg(s, "draw", "Draw", []); read_sources(s, "after", 8); read_tilebatch(s, "tb", 0, 0, 0)
    res, _ = run_named("wf_" + name, s)
    out[name] = dict(rows=rows, liq=liq, box=[X0, Y0], results={t: v for t, v in res if not t.startswith(("lm.", "find", "draw"))})
    print(name, {t: v for t, v in res if t in ("src.currentMax", "tb._queuedSpriteCount", "tb._batchCount")})
json.dump(out, open("../traces/stage1.json", "w"), indent=1, sort_keys=True)
