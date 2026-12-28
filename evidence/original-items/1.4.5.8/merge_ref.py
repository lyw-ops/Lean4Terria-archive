"""Capture same-type merging and dry movement in the native item phase."""
import json, sys
from pathlib import Path
from droplib import DStream, boot, new_miner, run_host, HOST, OSX
from droprun import WF

lab, world = (Path(arg).resolve() for arg in sys.argv[1:])
s = DStream()
boot(s, world)
new_miner(s)
cases = [
    [(2100,250,0), (2101,250,0)],  # same kind within 30 pixels
    [(2100,250,0), (2102,250,0)],  # generated 32 pixels apart
    [(2100,250,0), (2101,250,1)],  # different kinds overlap
    [(2100,250,0), (2101,250,0), (2100,249,0)],
    [(2100,250,1), (2101,250,1), (2102,250,0), (2103,250,0)],
]
for index, positions in enumerate(cases):
    s.clear_items()
    s.seed(4200 + index)
    for x,y,tile in positions:
        s.tile(dict(x=x, y=y, type=tile, active=True))
        s.callm("drop", "static", "KillTile_DropItems",
                [("i32", x), ("i32", y), ("tile", (x,y)), ("bool", False)], static_type="Terraria.WorldGen")
        s.tile(dict(x=x, y=y, type=0, active=False))
    for frame in range(9):
        if frame:
            s.callm("update", "maininst", "UpdateWorld_Items", [])
        s.items(f"items:{index}:{frame}")
        s.defsnap([("witem", k, t) for k,t in WF])
        for slot in range(len(positions)):
            s.snapi(f"drop:{index}:{frame}:{slot}", slot)
raw, log, ok = run_host(HOST, OSX, str(lab), "merge", s.end(), check=False)
if not ok:
    sys.exit(log[-3500:])
data = dict(s.decode(raw))
result = []
for index, positions in enumerate(cases):
    frames = []
    for frame in range(9):
        drops = []
        for item in data[f"items:{index}:{frame}"]:
            slot = item["slot"]
            r = data[f"drop:{index}:{frame}:{slot}"]
            drops.append(dict(slot=slot, item=item["type"], count=item["stack"],
                              position=[int(x, 16) for x in r["witem.position_bits"]],
                              velocity=[int(x, 16) for x in r["witem.velocity_bits"]],
                              age=r["witem.timeSinceItemSpawned"], grabbed=r["witem.beingGrabbed"],
                              wet=r["witem.wet"]))
        frames.append(drops)
    result.append(frames)
print(json.dumps(result,separators=(",",":")))
