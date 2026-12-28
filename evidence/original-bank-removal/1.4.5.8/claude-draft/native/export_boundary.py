#!/usr/bin/env python3
"""work/support_matrix.json -> ../fixture-boundary/support_matrix.json for lean/Boundary.lean.
Frames are kept only for frame-important tiles present here (vanilla Main.tileFrameImportant), as in a .wld."""
import json, os
FRAME_IMPORTANT = {3, 18, 19, 29, 97, 187, 463, 491}
d = json.load(open("work/support_matrix.json"))
def conv(cells):
    return [[x, y, t, fx if t in FRAME_IMPORTANT else -1, fy if t in FRAME_IMPORTANT else -1, sl, half, ina] for x, y, t, fx, fy, sl, half, ina in cells]
os.makedirs("../fixture-boundary", exist_ok=True)
cases = [dict(c, before=conv(c["before"]), after=conv(c["after"])) for c in d["cases"]]
json.dump(dict(source=d["source"], width=4200, height=1200, seed=1, cases=cases), open("../fixture-boundary/support_matrix.json", "w"))
print(len(cases), "cases")
