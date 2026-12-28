import sys
from swlib import *
step = int(sys.argv[1])
s = CStream(); setup_native(s, [], world=SWORLD)
if step >= 1:
    for f in ("treeBG1","corruptBG","snowBG"): s.gets(f, "Terraria.WorldGen", f, "i32")
if step >= 2: s.getf("bgStyle", "Main", "bgStyle", "i32"); s.getf("bgDelay", "Main", "bgDelay", "i32")
if step >= 3:
    s.setf("Main", "ignoreErrors", "bool", True); scall(s, "upd", "Terraria.Main", "UpdateSceneMetrics")
if step >= 4: s.callm2("dbg", "maininst", "DrawBG", [("null", None)]); s.getf("bgStyle2", "Main", "bgStyle", "i32"); s.getf("bgDelay2", "Main", "bgDelay", "i32")
r, log = run_work("exp3c", s); print(r)
