import time
from sortlib import *
s = base()
sf2reg(s, "Terraria.UI.ItemSorting", "_layerWhiteLists"); s.callm2("wl_count", "reg", "get_Count", [], ret="i32")
sf2reg(s, "Terraria.ID.ItemID", "Count"); s.callm2("count", "reg", "ToString", [], ret="str")
for t in (2, 3507, 28, 71):
    s.callm2("L%d" % t, "static", "GetSortingLayerIndex", [("i32", t)], ret="i32", static_type="Terraria.UI.ItemSorting")
t0 = time.time(); res, log = run("smoke", s); print(time.time() - t0); print(res)
