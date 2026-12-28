#!/usr/bin/env python3
"""Extend the production terrain and weather fixture through the BirdsV lifetime."""
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parent / "forest-desktop-integration"))
from capture_production_ambience import DesktopStream, native, sets

source = root.parent / "forest-desktop-integration/ambience-native/desktop-ambience-20261117.json"
recorded = json.loads(source.read_text())
reset_frames = {
    index: row for index, row in enumerate(recorded["frames"], 1) if row["windHash"] is not None
}


class RecordedWindStream(DesktopStream):
    def __init__(self):
        super().__init__()
        self.weather_frame = 0

    def callstatic(self, owner, name, *args, **kwargs):
        result = super().callstatic(owner, name, *args, **kwargs)
        if owner == "Terraria.IO.WorldFile" and name == "LoadWorld":
            for field in ("windCounter", "extremeWindCounter"):
                sets(self, "Terraria.Main", field, "i32", recorded["load"][field])
        return result

    def callm2(self, key, *args, **kwargs):
        result = super().callm2(key, *args, **kwargs)
        if key == "weather":
            self.weather_frame += 1
            if row := reset_frames.get(self.weather_frame):
                assert not row["windHash"]["extreme"]
                sets(self, "Terraria.Main", "windCounter", "i32", row["windCounter"])
        return result


native.ROOT = root / "birds-weather"
native.ROOT.mkdir(exist_ok=True)
native.CStream = RecordedWindStream
native.capture(native.instrument(), "birds-v", 10820, 20261117)
extended = json.loads((native.ROOT / "birds-v.json").read_text())
extended["loadHash"] = recorded["loadHash"]
assert extended["load"] == recorded["load"]
for index, row in reset_frames.items():
    extended["frames"][index - 1]["windHash"] = row["windHash"]
for index, (original, replayed) in enumerate(zip(recorded["frames"], extended["frames"]), 1):
    assert original == replayed, (index, [k for k in original if original[k] != replayed[k]])
(native.ROOT / "birds-v-replay.json").write_text(json.dumps(extended, separators=(",", ":")))
print(f"All {len(recorded['frames'])} recorded production frames matched before extending to 10820")
