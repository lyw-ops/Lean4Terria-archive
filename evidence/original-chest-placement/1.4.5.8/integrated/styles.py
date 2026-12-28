"""Read original default item placement styles and dresser drops from vanilla 1.4.5.8."""
from pathlib import Path
import json, sys
from sortlib import base, run, sf2reg, regf

here = Path(__file__).parent
table = json.loads(Path(sys.argv[1]).read_text())["items"]
items = [(int(item), int(data["createTile"])) for item, data in table.items()
         if int(data["createTile"]) in (21, 467, 88)]
s = base()
for item, tile in items:
    sf2reg(s, "Terraria.ID.ContentSamples", "ItemsByType")
    s.callm2("_", "reg", "get_Item", [("i32", item)], ret="reg")
    regf(s, "placeStyle")
    s.callm2(f"item.{item}.style", "reg", "ToString", [], ret="str")
for style in range(80):
    s.callm2(f"drop.{style}", "static", "GetItemDrop_Dressers", [("i32", style)],
             ret="i32", static_type="Terraria.WorldGen")
for tile in (21, 467, 88):
    for style in (0, 1, 12, 20, 35):
        for field, kind in (("StyleHorizontal", "bool"), ("StyleWrapLimit", "i32"),
                            ("StyleMultiplier", "i32"), ("StyleLineSkip", "i32"),
                            ("CoordinateFullWidth", "i32"), ("CoordinateFullHeight", "i32")):
            s.callm2("_", "static", "GetTileData", [("i32", tile), ("i32", style), ("i32", 0)],
                     ret="reg", static_type="Terraria.ObjectData.TileObjectData")
            s.callm2(f"tile.{tile}.{style}.{field}", "reg", "get_" + field, [], ret=kind)
result, _ = run("root_chest_styles", s)
r = dict(result)
rows = sorted([[item, tile, int(r[f"item.{item}.style"]["ret"])] for item, tile in items],
              key=lambda entry: (entry[1], entry[2]))
drops = [r[f"drop.{style}"]["ret"] for style in range(80)]
layouts = {tag: val["ret"] for tag, val in result if tag.startswith("tile.")}
(here / "styles.json").write_text(json.dumps(dict(items=rows, dresserDrops=drops, layouts=layouts), indent=2) + "\n")
for tile in (21, 467, 88):
    print(tile, [ (style, item) for item, tile_id, style in rows if tile_id == tile])
print("Dresser drops", drops)
print("Unique layouts", {int(t): {tuple(v for k, v in layouts.items() if k.startswith(f"tile.{t}.{n}.")) for n in (0,1,12,20,35)} for t in (21,467,88)})
