import sys
from swlib import *
step = int(sys.argv[1])
s = CStream(); setup_native(s, [], world=SWORLD)
if step >= 1: s.dump_arr("forest", "Terraria.ID.SurfaceBackgroundID+Sets", "IsForest", "bool")
if step >= 2: s.dump_arr("dsand", "Terraria.ID.TileID+Sets", "isDesertBiomeSand", "bool")
if step >= 3: s.dump_arr("treeX", "Terraria.Main", "treeX", "i32")
r, log = run_work("exp3b", s); print({k: (v if k != "dsand" else [i for i, b in enumerate(v) if b]) for k, v in r.items()})
