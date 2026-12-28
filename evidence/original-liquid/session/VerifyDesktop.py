from pathlib import Path
import hashlib
import json
import sys

import intlib
from intlib import IStream, HOST, OSX, boot, run_host
from rec import unpack

trial, scratch, receipt = map(Path, sys.argv[1:])

def load(label, replay=False):
    world = trial / f"liquid-{label}.wld"
    digest = hashlib.sha256(world.read_bytes()).hexdigest()
    intlib.WORLD = str(world)
    stream = IStream()
    boot(stream)
    stream.gets("loadFailed", "Terraria.WorldGen", "loadFailed", "bool")
    stream.gets("version", "Terraria.IO.WorldFile", "_versionNumber", "i32")
    stream.callm2s("valid", "Terraria.IO.WorldFile", "IsValidWorld",
                   [("str", str(world)), ("bool", False)], ret="bool")
    stream.snapworld("initial", True)
    if replay:
        stream.callm2s("remove", "Terraria.WorldGen", "KillTile",
                       [("i32", 2057), ("i32", 294), ("bool", False), ("bool", False), ("bool", True)])
        stream.callm2s("swap", "Terraria.Main", "SwapRandom", [("str", "UpdateLiquid")])
        for _ in range(240):
            stream.callm2s("tick", "Terraria.Liquid", "UpdateLiquid", [])
        stream.snapworld("end", True)
    data, log, ok = run_host(HOST, OSX, str(scratch), f"check_desktop_{label}", stream.end(), check=False)
    if not ok:
        raise RuntimeError(log[-2500:])
    rows = dict(stream.decode(data))
    assert rows["valid"] and rows["version"] == 326 and not rows["loadFailed"], label
    assert hashlib.sha256(world.read_bytes()).hexdigest() == digest
    def region(key):
        result = []
        for x,y,packed in rows[key]:
            cell = unpack(packed)
            if 2053 <= x <= 2061 and 291 <= y <= 295 and cell["liquid"]:
                result.append([x,y,cell["kind"],cell["liquid"]])
        return result
    return region("initial"), region("end") if replay else None

before, original = load("input", True)
played, _ = load("breach")
left_amount = lambda tiles: sum(a for x,_,_,a in tiles if x < 2057)
assert left_amount(before) == 0 and left_amount(played) > 0, (left_amount(before), left_amount(played))
assert played == original, (original, played)
receipt.write_text(json.dumps(dict(accepted=True, worldFormat=326, originalTicks=240,
    before=before, nativeReplayed=original, leanPlayedReadByOriginal=played,
    receiverWater=left_amount(played)), indent=2) + "\n")
print(f"Original accepted both saves and matched all {len(played)} liquid cells in the basin after the breach. "
      f"The receiving basin contains {left_amount(played)} liquid units.")
