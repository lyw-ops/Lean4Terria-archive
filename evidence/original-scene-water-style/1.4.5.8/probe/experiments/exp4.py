from swlib import *
s = CStream(); setup_native(s, [], world=SWORLD)
s.dump_arr("dsand", "Terraria.ID.TileID+Sets", "isDesertBiomeSand", "bool")
s.gets("tcount", "Terraria.ID.TileID", "Count", "u16") if False else None
r, log = run_work("exp4", s); print(r["dsand"])
