#!/usr/bin/env python3
"""Native ambience and weather, with desktop liquid settling and slot protection."""
from pathlib import Path
import sys

sys.dont_write_bytecode = True
root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parent / "original-forest-ambience"))
import capture as native
from craftlib import sets


class DesktopStream(native.CStream):
    def callmain(self, name, *args, **kwargs):
        result = super().callmain(name, *args, **kwargs)
        if name == "Initialize":
            sets(self, "Terraria.Liquid", "cycles", "i32", 7)
            sets(self, "Terraria.Liquid", "curMaxLiquid", "i32", 25000)
        return result

    def callm2(self, key, *args, **kwargs):
        if key == "windyDay":
            self.callstatic("Terraria.NPC", "UpdateProtectedSpawnSlots")
        return super().callm2(key, *args, **kwargs)


if __name__ == "__main__":
    native.ROOT = root / "ambience-native"
    native.ROOT.mkdir(exist_ok=True)
    native.CStream = DesktopStream
    seed, frames = map(int, sys.argv[1:])
    native.capture(native.instrument(), f"desktop-ambience-{seed}", frames, seed)
