#!/usr/bin/env python3
"""work/pf_square.json -> work/pf_square.platforms.json: the same rows with the read-back cells reduced to type / half /
slope for every cell and frameX / frameY for platform cells only. The centre's non-platform tiles re-roll their frame
number from WorldGen.genRand, which the host does not seed, so their frames differ between runs; nothing else does."""
import json
o = json.load(open("work/pf_square.json"))
rows = [dict(cells=r["cells"], after=[a[:5] + (a[5:7] if a[2] in (19, 427, 435, 436, 437, 438, 439) else []) for a in r["after"]]) for r in o["rows"]]
json.dump(dict(group="square-platforms", rows=rows), open("work/pf_square.platforms.json", "w"))
