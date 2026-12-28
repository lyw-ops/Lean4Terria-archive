#!/usr/bin/env python3
"""Capture the dry outer weather phase after a desktop-parameter world load."""
from pathlib import Path
import sys

sys.dont_write_bytecode = True
root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parent / "original-forest-clock/load"))
import capture_extended as native
from droplib import client_init


def base(stream, world):
    stream.info()
    stream.setf("Main", "dedServ", "bool", True)
    stream.new_main()
    stream.callstatic("Terraria.Lang", "InitializeLegacyLocalization")
    stream.callmain("Initialize")
    native.sets(stream, "Terraria.Liquid", "cycles", "i32", 7)
    native.sets(stream, "Terraria.Liquid", "curMaxLiquid", "i32", 25000)
    stream.seed(native.LOAD_SEED)
    stream.set_world(str(world))
    stream.callstatic("Terraria.WorldGen", "serverLoadWorldCallBack")
    stream.setf("Main", "netMode", "i32", 0)
    client_init(stream)


if __name__ == "__main__":
    native.ROOT = root / "weather-native"
    native.ROOT.mkdir(exist_ok=True)
    native.base = base
    native.capture(native.instrument(), int(sys.argv[1]), False, False, True)
