#!/usr/bin/env python3
"""Replay the weather stages in order on the full seed-42 world."""
import json
from pathlib import Path
import shutil
import struct
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
from capture_clock import (PROBE, WHO, OSX, GUC0, CStream, capture_rng, current_clock, current_critters,
                            npc_reg, player_reg, regf, regval, run_host, bstr)
from fullworld import base

WEATHER_FIELDS = {
    "windSpeedTarget": "f32", "windSpeedCurrent": "f32", "cloudBGActive": "f32",
    "cloudBGAlpha": "f32", "cloudAlpha": "f32", "maxRaining": "f32",
    "numClouds": "i32", "numCloudsTemp": "i32", "windCounter": "i32", "weatherCounter": "i32",
    "raining": "bool", "slimeRain": "bool", "slimeRainTime": "f64",
    "halloween": "bool", "xMas": "bool", "rainTime": "i32", "ladyBugRainBoost": "i32",
    "atmo": "f32", "thunderDelay": "i32", "lightning": "f32", "lightningSpeed": "f32",
    "_shouldUseWindyDayMusic": "bool",
}


def weather(s, prefix):
    for field, kind in WEATHER_FIELDS.items():
        s.gets(f"{prefix}.{field}", "Terraria.Main", field, kind)
    s.gets(f"{prefix}.sandstorm", "Terraria.GameContent.Events.Sandstorm", "Happening", "bool")


def build(world, frames=534):
    s = CStream()
    base(s, world)
    s.new_player()
    s.register(WHO)
    s.setf("player", "active", "bool", True)
    s.spawn(1)
    s.setf("Main", "myPlayer", "i32", WHO)
    player_reg(s)
    s.callm2("spawnscan", "reg", "UpdateSceneMetrics", [])
    player_reg(s)
    s.callm2("spawnbiomes", "reg", "UpdateBiomes", [])
    s.setf("Main", "gameMenu", "bool", False)

    s.getf("lifeMax", "player", "statLifeMax", "i32")
    s.getf("defense", "player", "statDefense", "i32")
    current_critters(s, "load")
    current_clock(s, "load")
    weather(s, "load")

    for i in range(1, frames + 1):
        p = f"f{i}"
        # Isolate the original outer weather calls, which use the unscoped
        # Main.rand in DoUpdate. A fixture-only key preserves the stream
        # across the harness's sequential SwapRandom calls.
        s.swap("ProbeOuterWeather")
        s.callm2("windyMusic", "maininst", "UpdateWindyDayState", [])
        s.callm2("cloudLayer", "maininst", "updateCloudLayer", [])
        s.callm2("weather", "maininst", "UpdateWeather", [("null", None), ("i32", 0)])
        weather(s, p + ".weather")
        capture_rng(s, p + ".weatherRng")

        s.b += (bytes([84]) + bstr("Terraria.Main, TerrariaServer") + bstr("_gameUpdateCount")
                + struct.pack("<I", GUC0 + i))
        s.swap("UpdatePlayers")
        s.calli("Update", WHO)
        s.swap("SpawnNPCs")
        s.callm("spawnNPCs", "maininst", "UpdateWorld_SpawnNPCs", [])
        s.swap("SpawnNPC")
        capture_rng(s, p + ".spawnRng")
        for slot in (2, 3):
            for member, fmt in (("active", "bool"), ("netID", "i32")):
                npc_reg(s, slot)
                regf(s, member)
                regval(s, f"{p}.slot{slot}.{member}", fmt)
        s.setf("player", "immune", "bool", True)
        s.setf("player", "immuneTime", "i32", 60)
        s.swap("UpdateNPCs")
        s.callm("updateNPCs", "maininst", "UpdateWorld_NPCs", [])
        s.swap("UpdateTime")
        s.callm("updateTime", "maininst", "UpdateWorld_Time", [])
        capture_rng(s, p + ".timeRng")
        current_clock(s, p + ".clock")
        weather(s, p + ".timeWeather")
        current_critters(s, p + ".timeCritters")
        player_reg(s)
        s.callm2("scan", "reg", "UpdateSceneMetrics", [])
    for flag, method, field in (("forceHalloweenForToday", "checkHalloween", "halloween"),
                                ("forceXMasForToday", "checkXMas", "xMas")):
        s.setf("Main", flag, "bool", True)
        s.callstatic("Terraria.Main", method)
        s.gets("season." + field, "Terraria.Main", field, "bool")
        s.setf("Main", flag, "bool", False)
        s.callstatic("Terraria.Main", method)
    return s


def run():
    world = ROOT / "weather.wld"
    shutil.copyfile(PROBE / "source/seed42_small.wld", world)
    s = build(world)
    (ROOT / "weather.save/Players").mkdir(parents=True, exist_ok=True)
    data, log, ok = run_host(PROBE / "host", OSX, ROOT, "weather", s.end(), check=False)
    (ROOT / "weather.trace.txt").write_text(log)
    if not ok:
        raise RuntimeError(log[-6500:])
    flat = {k: v["ret"] if isinstance(v, dict) else v for k, v in s.decode(data)}

    def fields(label, keys):
        return {key: flat[label + "." + key] for key in keys}

    def read_weather(label):
        values = fields(label, (*WEATHER_FIELDS, "sandstorm"))
        for name, kind in WEATHER_FIELDS.items():
            if kind == "f32":
                values[name] = struct.unpack("<I", struct.pack("<f", values[name]))[0]
        return values

    def rng(label):
        return dict(index=int(flat[label + ".index"]), table=[flat[f"{label}.rng{k}"] for k in range(56)])

    from capture_clock import CRITTERS
    frames = []
    for i in range(1, 535):
        p = f"f{i}"
        frames.append(dict(
            afterWeather=read_weather(p + ".weather"), weatherRng=rng(p + ".weatherRng"),
            afterTime=read_weather(p + ".timeWeather"), timeRng=rng(p + ".timeRng"),
            spawnRng=rng(p + ".spawnRng"), clock=fields(p + ".clock", ("time", "day", "moon", "dayRate")),
            critters=fields(p + ".timeCritters", CRITTERS),
            slots=[[flat[f"{p}.slot{slot}.active"], flat[f"{p}.slot{slot}.netID"]] for slot in (2, 3)]))
    result = dict(lifeMax=flat["lifeMax"], defense=flat["defense"], load=read_weather("load"),
                  clock=fields("load", ("time", "day", "moon", "dayRate")), frames=frames,
                  season=fields("season", ("halloween", "xMas")), critters=fields("load", CRITTERS))
    (ROOT / "weather.json").write_text(json.dumps(result, separators=(",", ":")))
    print("load", result["load"])
    for i in (1, 148, 534):
        row = frames[i-1]
        print(i, row["clock"], row["slots"], row["afterWeather"])
    print("forced seasonal flags", result["season"])


if __name__ == "__main__":
    run()
