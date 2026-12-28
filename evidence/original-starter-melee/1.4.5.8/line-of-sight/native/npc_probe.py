import json
from meleelib import *
s = CStream(); setup_native(s, [(0, 24, 1)], 2057, 296)
spawn_npc(s, "slot", 2061 * 16, 296 * 16, 1)
npc_fields(0)(s, "")
res, _ = run_named("npc_probe", s)
for t, v in res:
    if t == "slot" or t.startswith("npc."): print(t, unpack(NPC_KINDS.get(t, "i32"), v) if t != "slot" else v)
