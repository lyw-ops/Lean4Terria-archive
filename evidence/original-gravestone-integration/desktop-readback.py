"""Read the actual Lean macOS exports with Terraria 1.4.5.8."""
import json
import struct
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
native = root.parent / "original-starter-melee/1.4.5.8/native"
sys.path.insert(0, str(native))
from voidlib import CStream, WHO, cells2, host_base
from meleelib import regf, regidx, regstr, sf2reg
from plrlib import HOST, OSX, run_host


def sign_records(path):
    data = path.read_bytes()
    first, last = struct.unpack_from("<ii", data, 26 + 3 * 4)
    count, = struct.unpack_from("<h", data, first)
    offset = first + 2
    records = []
    for _ in range(count):
        length = 0
        shift = 0
        while True:
            part = data[offset]
            offset += 1
            length |= (part & 127) << shift
            if part < 128:
                break
            shift += 7
        text = data[offset:offset + length].decode("utf-8")
        offset += length
        x, y = struct.unpack_from("<ii", data, offset)
        offset += 8
        records.append(dict(text=text, x=x, y=y))
    assert offset == last
    return records


def capture(tag, world, character, query=None):
    s = CStream()
    host_base(s, str(world))
    s.gets("worldFailed", "Terraria.WorldGen", "loadFailed", "bool")
    if query:
        x, y = query
        s.dump2("tiles", x, y, x + 1, y + 1)
        s.callm2("signIndex", "static", "ReadSign", [("i32", x + 1), ("i32", y + 1), ("bool", False)],
                 ret="i32", static_type="Terraria.Sign")
        sf2reg(s, "Terraria.Main", "sign")
        regidx(s, 0)
        regf(s, "text")
        regstr(s, "inscription")
    s.callm2("load", "static", "GetFileData", [("str", str(character)), ("bool", False)],
             ret="reg", static_type="Terraria.Player")
    s.callm2("player", "reg", "get_Player", [], ret="player")
    s.register(WHO)
    for field in ("loadStatus", "statLife", "statLifeMax", "numberOfDeathsPVE"):
        s.getf(field, "player", field, "i32")
    s.getstr("name", "player", "name")
    s.dumpinv("inventory")
    (root / f"{tag}.save/Players").mkdir(parents=True, exist_ok=True)
    raw, log, ok = run_host(HOST, OSX, str(root), tag, s.end(), check=False)
    (root / f"{tag}.log").write_text(log)
    if not ok:
        raise RuntimeError(log[-3000:])
    result = dict(s.decode(raw))
    assert not result["worldFailed"] and result["loadStatus"] == 0
    if query:
        result["tiles"] = [dict(x=tx, y=ty, **tile) for (tx, ty), tile in
                           cells2(result["tiles"], x, y, x + 1, y + 1).items()]
    return result


source = root / "desktop-arena.wld"
export = root / "desktop-played.wld"
assert sign_records(source) == []
saved = sign_records(export)
assert saved
assert sign_records(root / "desktop-reopened.wld") == saved
tombstone = saved[0]
assert tombstone["text"].startswith("Gravestone Practice ") and " by Green Slime.\n" in tombstone["text"]
before = capture("desktop-before-native", source, root / "desktop-input.plr")
after = capture("desktop-after-native", export, root / "desktop-played.plr", (tombstone["x"], tombstone["y"]))
reopened = capture("desktop-reopened-native", root / "desktop-reopened.wld", root / "desktop-reopened.plr",
                   (tombstone["x"], tombstone["y"]))
assert after["numberOfDeathsPVE"] > before["numberOfDeathsPVE"]
assert after["inscription"]["ret"] == tombstone["text"] and after["signIndex"]["ret"] == 0
assert len(after["tiles"]) == 4 and all(t["active"] and t["type"] == 85 for t in after["tiles"])
assert after["tiles"][0]["frameX"] // 36 >= 6
assert reopened == after
(root / "desktop-readback.json").write_text(json.dumps({"signs": saved, "before": before, "after": after,
                                                       "reopened": reopened},
                                                       ensure_ascii=False, indent=2) + "\n")
print(f"Terraria read the player deaths ({before['numberOfDeathsPVE']} -> {after['numberOfDeathsPVE']}) and a four-cell golden tombstone.")
print(tombstone["text"])
