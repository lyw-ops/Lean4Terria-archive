"""Native check of two worlds produced by the desktop editor and Copper Pickaxe."""
import json
import struct
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
native = root.parents[1] / "original-starter-melee/1.4.5.8/native"
sys.path.insert(0, str(native))
from voidlib import CStream, WHO, cells2, host_base
from meleelib import regf, regidx, regstr, sf2reg
from plrlib import HOST, OSX, run_host


def read(tag, path, x, y, character=None):
    stream = CStream()
    host_base(stream, str(path))
    stream.gets("worldFailed", "Terraria.WorldGen", "loadFailed", "bool")
    stream.dump2("tiles", x, y, x + 1, y + 1)
    stream.callm2("signIndex", "static", "ReadSign", [("i32", x + 1), ("i32", y + 1), ("bool", False)],
                  ret="i32", static_type="Terraria.Sign")
    if character:
        stream.callm2("load", "static", "GetFileData", [("str", str(character)), ("bool", False)],
                      ret="reg", static_type="Terraria.Player")
        stream.callm2("player", "reg", "get_Player", [], ret="player")
        stream.register(WHO)
        stream.getf("loadStatus", "player", "loadStatus", "i32")
        stream.dumpinv("inventory")
    else:
        sf2reg(stream, "Terraria.Main", "sign")
        regidx(stream, 0)
        regf(stream, "text")
        regstr(stream, "inscription")
    (root / f"{tag}.save/Players").mkdir(parents=True, exist_ok=True)
    raw, log, ok = run_host(HOST, OSX, str(root), tag, stream.end(), check=False)
    (root / f"{tag}.log").write_text(log)
    if not ok:
        raise RuntimeError(log[-3000:])
    result = dict(stream.decode(raw))
    result["tiles"] = [dict(x=tx, y=ty, **tile) for (tx, ty), tile in
                       cells2(result["tiles"], x, y, x + 1, y + 1).items()]
    assert not result["worldFailed"]
    return result


original = json.loads((root.parent / "desktop-readback.json").read_text())["signs"][0]
x, y = original["x"], original["y"]
edited = read("edited-readback", root / "edited.wld", x, y)
mined = read("mined-readback", root / "mined.wld", x, y, root / "mined.plr")
assert edited["signIndex"]["ret"] == 0 and edited["inscription"]["ret"] == original["text"] + "\n"
assert len(edited["tiles"]) == 4 and all(t["active"] and t["type"] == 85 for t in edited["tiles"])
for tile in mined["tiles"]:
    assert not tile["active"]
assert mined["signIndex"]["ret"] == -1 and mined["loadStatus"] == 0
assert [item for item in mined["inventory"] if item[0] == 3230] == [(3230, 1, 0)]
raw = (root / "mined.wld").read_bytes()
assert struct.unpack_from("<h", raw, struct.unpack_from("<i", raw, 38)[0])[0] == 0
(root / "desktop-sign-readback.json").write_text(json.dumps({"edited": edited, "mined": mined}, ensure_ascii=False, indent=2) + "\n")
print("Terraria read the saved line feed, the removed sign and four tiles, and the recovered item 3230.")
