"""Confirm Lean sign bytes in the original 1.4.5.8 loader."""
import json
import struct
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
probe = root.parent / "original-forest-spawn/1.4.5.8/probe"
sys.path.insert(0, str(probe))
from slimelib import CStream, HOST, OSX, host_base, regf, regidx, regstr, regval, run_host, sf2reg


def sections(path):
    data = path.read_bytes()
    count, = struct.unpack_from("<H", data, 24)
    offsets = (*struct.unpack_from(f"<{count}i", data, 26), len(data))
    assert all(a <= b for a, b in zip(offsets, offsets[1:]))
    return [data[a:b] for a, b in zip(offsets, offsets[1:])]


def sign_index(x, y):
    return f"signIndex:{x},{y}"


def run():
    source = probe / "source/seed42_small.wld"
    world = root / "signs.wld"
    original = sections(source)
    edited = sections(world)
    assert sections(root / "unchanged.wld") == original
    assert original[:1] == edited[:1] and original[2] == edited[2] and original[4:] == edited[4:]
    assert original[1] != edited[1] and original[3] != edited[3]
    print("All section bytes preserved aside from edited tiles and signs.")

    s = CStream()
    host_base(s, str(world))
    for slot in (0, 1):
        for field, kind in (("text", "str"), ("x", "i32"), ("y", "i32")):
            sf2reg(s, "Terraria.Main", "sign")
            regidx(s, slot)
            regf(s, field)
            if kind == "str":
                regstr(s, f"{field}:{slot}")
            else:
                regval(s, f"{field}:{slot}", kind)
    for x, y in ((2057, 294), (2058, 295), (2061, 294), (2062, 295), (2062, 296)):
        s.callm2(sign_index(x, y), "static", "ReadSign", [("i32", x), ("i32", y), ("bool", False)],
                 ret="i32", static_type="Terraria.Sign")
    tag = "native-sign-readback"
    (root / f"{tag}.save/Players").mkdir(parents=True, exist_ok=True)
    data, log, ok = run_host(HOST, OSX, str(root), tag, s.end(), check=False)
    (root / f"{tag}.log").write_text(log)
    if not ok:
        raise RuntimeError(log[-5000:])
    actual = {key: value["ret"] if isinstance(value, dict) else value for key, value in s.decode(data)}
    expected = {
        "text:0": "Death Probe was slain by Green Slime.\n11/17/2026\n" + "墓🙂" * 44,
        "text:1": "", "x:0": 2057, "x:1": 2061, "y:0": 294, "y:1": 294,
        sign_index(2057, 294): 0, sign_index(2058, 295): 0, sign_index(2061, 294): 1,
        sign_index(2062, 295): 1, sign_index(2062, 296): -1,
    }
    assert all(actual.get(key) == value for key, value in expected.items()), actual
    (root / f"{tag}.json").write_text(json.dumps(expected, ensure_ascii=False, indent=2) + "\n")
    print("Terraria 1.4.5.8 read both inscriptions from the Lean save, including the lower-right queries.")


if __name__ == "__main__":
    run()
