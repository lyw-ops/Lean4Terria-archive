"""Capture the saved NPCs before any spawn probe clears their slots."""

import json
from pathlib import Path
import shutil
import sys

folder = Path(__file__).resolve().parent
sys.path.insert(0, str(folder / "probe"))
from slimelib import CStream, host_base, npc_reg, regf, regval, run_named

world = folder / "probe/work/saved-npcs.wld"
shutil.copyfile(folder / "probe/source/seed42_small.wld", world)
world.chmod(0o644)
stream = CStream()
host_base(stream, str(world))
fields = {"active": "bool", "type": "i32", "position": "vec2", "homeless": "bool",
          "homeTileX": "i32", "homeTileY": "i32", "townNpcVariationIndex": "i32", "homelessDespawn": "bool"}
for slot in range(200):
    prefix = f"npc{slot}."
    for key, kind in fields.items():
        npc_reg(stream, slot)
        regf(stream, key)
        regval(stream, prefix + key, kind)
    npc_reg(stream, slot)
    stream.callm2(prefix + "name", "reg", "get_GivenName", [], ret="str")
raw, _ = run_named("saved_world_npcs", stream)
data = dict(raw)
saved = []
for slot in range(200):
    prefix = f"npc{slot}."
    if data[prefix + "active"]:
        record = {key: data[prefix + key] for key in fields if key != "active"}
        record["name"] = data[prefix + "name"]["ret"]
        saved.append(record)
print(json.dumps(saved, indent=2))
