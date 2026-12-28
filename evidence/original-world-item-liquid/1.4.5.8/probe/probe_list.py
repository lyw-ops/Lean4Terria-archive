from dungeon import *
s = CStream(); setup_native(s, [(0, 3506, 1)], **STAND)
recipe_chests(s, "a")
res, _ = run_named("probe_list", s); print(dict(res)["a"])
