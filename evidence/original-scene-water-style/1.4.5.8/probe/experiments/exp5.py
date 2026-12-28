import sys
from swlib import *
cand = sys.argv[1]
s = CStream(); setup_native(s, [], world=SWORLD)
s.gets("low", cand, "lowTiles", "bool")
r, log = run_work("exp5", s); print(cand, r.get("low"))
