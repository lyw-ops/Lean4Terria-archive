"""Read clock and saved NPCs through the locally installed 1.4.5.8 program."""
import json
import argparse
import struct
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parent / "original-forest-spawn/1.4.5.8/probe"))
from forestlib import CStream, cells2, npc_reg, regf, regidx, regstr, regval, sf2reg
from plrlib import HOST, OSX, run_host
from voidlib import host_base


def measured(path, grave=False):
    stream = CStream()
    host_base(stream, str(path))
    stream.gets("failed", "Terraria.WorldGen", "loadFailed", "bool")
    stream.gets("time", "Terraria.Main", "time", "f64")
    stream.gets("dayTime", "Terraria.Main", "dayTime", "bool")
    stream.gets("moon", "Terraria.Main", "moonPhase", "i32")
    stream.gets("anglerQuest", "Terraria.Main", "anglerQuest", "i32")
    for field, kind in (("windSpeedTarget", "f32"), ("windSpeedCurrent", "f32"), ("numClouds", "i32")):
        stream.gets(field, "Terraria.Main", field, kind)
    for slot in range(2):
        for name, kind in (("type", "i32"), ("position", "vec2"), ("homeless", "bool"),
                           ("homeTileX", "i32"), ("homeTileY", "i32")):
            npc_reg(stream, slot)
            regf(stream, name)
            regval(stream, f"slot{slot}.{name}", kind)
        npc_reg(stream, slot)
        regf(stream, "_givenName")
        regstr(stream, f"slot{slot}.name")
    if grave:
        stream.dump2("grave", 2104, 305, 2105, 306)
        stream.callm2("graveSignIndex", "static", "ReadSign", [("i32", 2105), ("i32", 306), ("bool", False)],
                      ret="i32", static_type="Terraria.Sign")
        sf2reg(stream, "Terraria.Main", "sign")
        regidx(stream, 0)
        regf(stream, "text")
        regstr(stream, "graveText")
    tag = path.stem + "-native-read"
    (root / f"{tag}.save/Players").mkdir(parents=True, exist_ok=True)
    result, log, ok = run_host(HOST, OSX, str(root), tag, stream.end(), check=False)
    (root / f"{tag}.host.log").write_text(log)
    if not ok:
        raise RuntimeError(log[-4000:])
    data = {k: v["ret"] if isinstance(v, dict) and "ret" in v else v for k, v in stream.decode(result)}
    assert not data["failed"]
    if isinstance(data["time"], int):
        data["time"] = struct.unpack("<d", struct.pack("<Q", data["time"]))[0]
    for slot in range(2):
        key = f"slot{slot}.position"
        data[key] = [struct.unpack("<f", struct.pack("<I", b))[0] for b in data[key]]
    if grave:
        data["grave"] = [[x, y, t["type"], t["frameX"], t["frameY"]]
                         for (x, y), t in cells2(data["grave"], 2104, 305, 2105, 306).items()]
        assert data["grave"] == [[2104, 305, 85, 72, 0], [2104, 306, 85, 72, 18],
                                  [2105, 305, 85, 90, 0], [2105, 306, 85, 90, 18]]
        assert data["graveSignIndex"] == 0 and data["graveText"]
    return data


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--grave", action="store_true")
    parser.add_argument("baseline")
    parser.add_argument("world", nargs="+")
    opts = parser.parse_args()
    baseline = measured(Path(opts.baseline).resolve())
    assert baseline["slot0.type"] == 37 and baseline["slot1.type"] == 22
    assert baseline["slot1.name"] == "Levi"
    for original_path in opts.world:
        path = Path(original_path).resolve()
        update = measured(path, opts.grave)
        for key in ("slot0.type", "slot1.type", "slot0.name", "slot1.name", "moon", "dayTime"):
            assert update[key] == baseline[key], (key, update[key], baseline[key])
        assert update["time"] > baseline["time"], (update, baseline)
        assert update["slot0.position"] != baseline["slot0.position"]
        assert update["slot1.position"] != baseline["slot1.position"]
        (root / f"{path.stem}-native-readback.json").write_text(
            json.dumps({"baseline": baseline, "updated": update}, indent=2) + "\n")
        print(path.name, update)


if __name__ == "__main__":
    main()
