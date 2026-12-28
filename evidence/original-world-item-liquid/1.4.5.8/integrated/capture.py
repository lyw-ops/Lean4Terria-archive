"""Capture Player.Update and UpdateItems in native order, with pickup and a same-frame lava pour."""
from pathlib import Path
import json
import sys

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "probe"))
from capture_items import (CStream, F, bits, ntick, pool, run_named, setliquid, setup_native,
                           snap, stone, air, struct)


def capture(name, stand, floor, tiles, liquids, spawns, inventory, script, liquid_ticks):
    s = CStream()
    setup_native(s, inventory, stand, floor)
    for tile in tiles:
        s.tile(tile)
    for liq in liquids:
        setliquid(s, *liq)
    s.b += bytes([57]) + struct.pack("<i", 4242)
    for k, (x, y, item, n) in enumerate(spawns):
        s.callm2(f"spawn{k}", "static", "NewItem",
                 [("null", None), ("i32", x), ("i32", y), ("i32", 16), ("i32", 16),
                  ("i32", item), ("i32", n)] + [("null", None)] * 5,
                 ret="i32", static_type="Terraria.Item")
    slots = range(len(spawns))
    frames = [(keys, target) for keys, target, n in script for _ in range(n)]
    for i, (keys, target) in enumerate(frames, 1):
        ntick(s, keys, target)
        for field, kind in (("position", "vec2"), ("velocity", "vec2"), ("wet", "bool"), ("wetCount", "u8"),
                            ("honeyWet", "bool"), ("itemTime", "i32"), ("itemAnimation", "i32")):
            s.getf(f"p{i}.{field}", "player", field, kind)
        s.dumpinv(f"inv{i}")
        s.swap("UpdateItems")
        s.callm(f"items{i}", "maininst", "UpdateWorld_Items", [])
        snap(s, f"i{i}", slots)
        if liquid_ticks and i % 2 == 0:
            s.swap("UpdateLiquid")
            s.callm2(f"liquid{i}", "static", "UpdateLiquid", [], static_type="Terraria.Liquid")
        if target:
            s.dump_tiles(f"tile{i}", *target, *target)
    data, _ = run_named(f"root_items_{name}", s)
    data = dict(data)
    assert [data[f"spawn{i}"]["ret"] for i in slots] == list(slots)
    ticks = []
    for i, (keys, target) in enumerate(frames, 1):
        f = {k: v for k, v in data.items() if k.startswith(f"p{i}.")}
        p = {k.split(".", 1)[1]: v for k, v in f.items()}
        for field in ("position", "velocity"):
            p[field + "_bits"] = [bits(value) for value in p.pop(field)]
        ds = []
        for slot in slots:
            d = {k: data[f"i{i}.{slot}.{k}"] for k, _ in F}
            d.update({k: data[f"i{i}.{slot}.{k}"]["ret"] for k in ("active", "type", "stack")})
            for field in ("position", "velocity"):
                d[field + "_bits"] = [bits(value) for value in d[field]]
            ds.append(d)
        t = dict(keys=keys, target=target, player=p, items=ds,
                 inv=[[j, item, stack] for j, (item, stack, _) in enumerate(data[f"inv{i}"]) if item and j < 58])
        if target:
            t["liquid"] = list(struct.unpack("<HBBBBhhH", data[f"tile{i}"]))[3:5]
        ticks.append(t)
    (here / f"{name}.json").write_text(json.dumps(dict(stand=stand, floor=floor, tiles=tiles, liquids=liquids,
        spawns=spawns, inventory=inventory, liquid_ticks=liquid_ticks, frames=ticks), indent=1) + "\n")
    print(name, len(ticks), ticks[-1]["inv"], [(it["type"], it["active"]) for it in ticks[-1]["items"]])


if __name__ == "__main__":
    tiles, liquids = pool(kind=2)
    capture("honey_pickup", 2059, 301, tiles, liquids,
            [(2058 * 16, 299 * 16, 3, 4), (2063 * 16, 299 * 16, 3, 7),
             (2064 * 16, 300 * 16, 2, 8)], [(0, 3509, 1)],
            [([], None, 5), (["Right"], None, 90), ([], None, 15), (["Left"], None, 70)], False)
    tiles = [stone(x, 296) for x in range(2050, 2063)] + [stone(2057, 295), stone(2059, 295), air(2058, 295)]
    capture("pour_then_burn", 2053, 296, tiles, [],
            [(2058 * 16, 295 * 16, 2, 1), (2058 * 16, 295 * 16, 173, 2)], [(0, 4820, 1)],
            [(["MouseLeft"], (2058, 295), 1), ([], None, 39)], True)
