"""Read the original Prefix(-1) and next RNG value for eight seeds per craftable item."""
from pathlib import Path
import json
from capture_prefixes import startup, item, run

here=Path(__file__).resolve().parent
pools=json.loads((here/"prefixes.json").read_text())["pools"]
types=list(map(int,pools))
seeds=(1, 2, 3, 17, 42, 202, 4242, 19999)
rows=[]
for start in range(0,len(types),120):
    s=startup()
    for type_id in types[start:start+120]:
        for seed in seeds:
            s.seedrand(seed)
            item(s,type_id)
            s.callm2("prefix","reg","Prefix",[("i32",-1)],ret="bool")
            s.dumpreg(f"item.{type_id}.{seed}")
            s.sf2reg("Terraria.Main","rand")
            s.callm2(f"random.{type_id}.{seed}","reg","Next",[],ret="i32")
    data=run(f"root_recipe_prefix_all_{start}",s)
    for type_id in types[start:start+120]:
        for seed in seeds:
            rows.append((type_id,seed,data[f"item.{type_id}.{seed}"]["$item"][2],data[f"random.{type_id}.{seed}"]))
(here/"prefix-verify.tsv").write_text("\n".join("\t".join(map(str,row)) for row in rows)+"\n")
print(len(rows),"original prefix draws")
