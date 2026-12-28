"""Run original seed translation and isolated ordinary tile drop spawning."""
import json
import sys
from pathlib import Path
from droplib import DStream, boot, new_miner, run_host, HOST, OSX
from droprun import WF

lab = Path(sys.argv[1]).resolve()
world = Path(sys.argv[2]).resolve()
s = DStream()
boot(s, world)
new_miner(s)
texts = ["42", "-42", "+42", "  +42\t", "0", "2147483647", "-2147483648",
         "2147483648", "-2147483649", "040", "2.1.1.42", "Lean4Terria", "", "泰拉瑞亚", "🌳", "-+42", " 42\x00"]
for j, value in enumerate(texts):
    s.callm(f"seed{j}", "static", "TranslateSeed", [("str", value)], ret="i32",
            static_type="Terraria.IO.WorldFileData")
seeds = [0, 1, 42, 1729, 2147483647, -2147483648, -161803398, 8675309]
for seed in seeds:
    s.clear_items()
    s.seed(seed)
    for slot in range(12):
        x, y = 2104 + slot, 301
        tile = [0, 1, 7][slot % 3]
        s.tile(dict(x=x, y=y, type=tile, active=True))
        s.callm("drop", "static", "KillTile_DropItems",
                [("i32", x), ("i32", y), ("tile", (x,y)), ("bool", False)], static_type="Terraria.WorldGen")
        s.defsnap([("witem", k, t) for k, t in WF])
        s.snapi(f"spawn:{seed}:{slot}", slot)
    s.items(f"items:{seed}")
raw, log, ok = run_host(HOST, OSX, str(lab), "seed-spawn", s.end(), check=False)
if not ok:
    sys.exit(log[-3500:])
d = dict(s.decode(raw))
answer = dict(seeds=[[value, d[f"seed{j}"]["ret"]] for j, value in enumerate(texts)], spawns=[])
for seed in seeds:
    rows = []
    for item in d[f"items:{seed}"]:
        slot = item["slot"]
        r = d[f"spawn:{seed}:{slot}"]
        rows.append(dict(slot=slot, item=item["type"], count=item["stack"],
                         position=[int(x,16) for x in r["witem.position_bits"]],
                         velocity=[int(x,16) for x in r["witem.velocity_bits"]],
                         age=r["witem.timeSinceItemSpawned"], grabbed=False, wet=r["witem.wet"]))
    answer["spawns"].append(dict(seed=seed, rows=rows))
print(json.dumps(answer,ensure_ascii=False,separators=(",",":")))
