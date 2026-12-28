from pathlib import Path
import json
import struct
import sys

import intlib
from intlib import IStream, HOST, OSX, boot, run_host

trial, scratch, receipt = map(Path, sys.argv[1:])
region = (2052, 291, 2062, 296)
cell = struct.Struct("<HBBBBhhHiiBBBB")

def record(name, place):
    path = str(trial / f"liquid-{name}.wld")
    intlib.WORLD = path
    s = IStream()
    boot(s)
    if place:
        s.callm2s("placed", "Terraria.WorldGen", "PlaceTile",
                   [("i32", 2057), ("i32", 294), ("i32", 0), ("bool", False), ("bool", False),
                    ("i32", -1), ("i32", 0)], ret="bool")
        s.callm2s("swap", "Terraria.Main", "SwapRandom", [("str", "UpdateLiquid")])
        for _ in range(240):
            s.callm2s("update", "Terraria.Liquid", "UpdateLiquid", [])
    else:
        s.gets("failed", "Terraria.WorldGen", "loadFailed", "bool")
        s.callm2s("valid", "Terraria.IO.WorldFile", "IsValidWorld",
                   [("str", path), ("bool", False)], ret="bool")
        s.loadv2("raw", path)
    x0,y0,x1,y1 = region
    s.b += bytes([56]) + struct.pack("<4i", *region)
    s.plan.append(("region", ("raw", cell.size * ((x1-x0+1) * (y1-y0+1)))))
    data, log, ok = run_host(HOST, OSX, str(scratch), f"check_placement_{name}", s.end(), check=False)
    if not ok:
        raise RuntimeError(log[-2500:])
    fields = dict(s.decode(data))
    if place:
        assert fields["placed"], "Original failed to refill the breach"
    else:
        assert fields["valid"] and not fields["failed"], "Original rejected placement save"
    out = {}
    for i, (x,y) in enumerate((x,y) for x in range(x0,x1+1) for y in range(y0,y1+1)):
        typ, fl, slope, liquid, liquid_type, *_ = cell.unpack_from(fields["region"], i * cell.size)
        out[x,y] = dict(tile=typ if fl & 1 else None, shape=(bool(fl & 2), slope),
                        amount=liquid, kind=liquid_type if liquid else None)
    return out

expected = record("breach", True)
actual = record("played", False)
different = [(xy, v, actual[xy]) for xy,v in expected.items() if v != actual[xy]]
if different:
    raise SystemExit(f"Native placement mismatch in {len(different)} cells: {different[:8]}")
assert actual[2057,294]["tile"] == 0
receipt.write_text(json.dumps(dict(accepted=True, tileCount=len(actual), barrier=actual[2057,294],
                                  region=[[x,y,v] for (x,y),v in actual.items()]), indent=2) + "\n")
print(f"Original placed the same dirt block and verified all {len(actual)} tiles and liquid amounts in the saved basin.")
