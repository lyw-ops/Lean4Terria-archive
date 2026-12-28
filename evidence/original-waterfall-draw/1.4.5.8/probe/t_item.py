from projlib import *
from banklib import player_reg
import sys
s = CStream(); setup_native(s, [], stand=2055, floor=296)
s.setinv(10, 2, 1)
mode = sys.argv[1]
if mode == "a": player_reg(s); regf(s, "inventory"); regidx(s, 10); regfield(s, "rare", "rare", "i32")
if mode == "b": sf2reg(s, "Terraria.ID.ItemID+Sets", "IsLavaImmuneRegardlessOfRarity"); regidx(s, 2); s.callm2("x", "reg", "ToString", [], ret="str")
if mode == "c": player_reg(s); regf(s, "inventory"); regidx(s, 10); s.callm2("x", "reg", "ToString", [], ret="str")
res, _ = run_named("t_item_" + mode, s); print(mode, res[-1])
