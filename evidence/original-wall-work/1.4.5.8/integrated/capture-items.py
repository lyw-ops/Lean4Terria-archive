"""Read every default item's wall placement or hammer inputs from Terraria 1.4.5.8."""
import json
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "native"))
from voidlib import WORLD, item_field, run_named, setup_native, sf2reg
from craftlib import CStream

s = CStream()
setup_native(s, [], 2057, 296, WORLD)
sf2reg(s, "Terraria.ID.ItemID+Sets", "ItemNoGravity")
s.callm2("length", "reg", "get_Length", [], ret="i32")
count = dict(run_named("wall_catalog_count", s)[0])["length"]["ret"]

fields = ("createWall", "hammer", "useTime", "useAnimation", "tileBoost", "autoReuse", "consumable", "pick", "axe")
def scan(ids, fields, name):
    s = CStream()
    setup_native(s, [], 2057, 296, WORLD)
    for item in ids:
        s.setinv(0, item, 1)
        for field in fields:
            item_field(s, "inventory", 0, field, f"{item}.{field}")
    rows = dict(run_named(name, s)[0])
    def parse(v):
        if v == "True": return True
        if v == "False": return False
        return int(v)
    return {int(item): {field:parse(rows[f"{item}.{field}"]["ret"]) for field in fields} for item in ids}

present = scan(range(1, count), fields[:2], "wall_catalog_all_ids")
matches = [t for t, v in present.items() if v["createWall"] >= 0 or v["hammer"] > 0]
data = scan(matches, fields, "wall_catalog_filtered")
(here / "catalog-native.json").write_text(json.dumps({"count":count,"items":data}, indent=2)+"\n")
print(f"Read {count-1} native item types. {sum(d['createWall']>=0 for d in data.values())} wall items and {sum(d['hammer']>0 for d in data.values())} hammers.")
print("Non-auto reuse and nonconsumable:", [[i,d] for i,d in data.items() if not d["autoReuse"] or d["createWall"]>=0 and not d["consumable"]])
print("Non-zero tile boosts:", [[i,d["tileBoost"]] for i,d in data.items() if d["tileBoost"]])
