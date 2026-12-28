"""Inspect the original 1.4.5.8 chest records in the desktop export."""
import json
import re
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "harness"))
from sortlib import CStream, host_base, run_named, regf, regidx, sf2reg
from dungeon import chest_reg

world = Path(sys.argv[1]).resolve()
rows = [(int(i), int(tile), int(x), int(y)) for i, tile, x, y in
        re.findall(r"slot (\d+): (\d+) at \((\d+),(\d+)\)", (here / "fixture.log").read_text())]
assert len(rows) == 2
s = CStream()
host_base(s, str(world))
s.gets("failed","Terraria.WorldGen","loadFailed","bool")
for index, tile, x, y in rows:
    s.callm2(f"{index}.found", "static", "FindChest", [("i32", x), ("i32", y)],
             ret="i32", static_type="Terraria.Chest")
    chest_reg(s, index)
    regf(s, "name")
    s.callm2(f"{index}.name", "reg", "ToString", [], ret="str")
    for key in ("type", "stack", "prefix"):
        chest_reg(s, index)
        regf(s, "item")
        regidx(s, 0)
        regf(s, key)
        s.callm2(f"{index}.{key}", "reg", "ToString", [], ret="str")
got = dict(run_named("desktop_rename_" + world.stem, s)[0])
assert not got["failed"]
result=[]
for index, tile, x, y in rows:
    assert got[f"{index}.found"]["ret"] == index
    items = [int(got[f"{index}.{key}"]["ret"]) for key in ("type","stack","prefix")]
    assert items == [3509,1,38], items
    result.append({"slot":index, "tile":tile, "x":x, "y":y, "name":got[f"{index}.name"]["ret"], "firstSlot":items})
print(json.dumps(result, indent=2, ensure_ascii=False))
