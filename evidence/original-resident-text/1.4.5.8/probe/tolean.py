#!/usr/bin/env python3
"""cases/<scenario>.json (one vanilla capture) -> cases/<scenario>.txt, the plain-text input of replay/Replay.lean.

Every value comes from the capture.  World bool statics that the interpreted path read (needs.json) and that are not real
inputs of the Lean model become `off` lines (they must be false for the transcribed scope); likewise the player's zone
and buff flags become `poff` lines.  Doubles and floats are written as their IEEE bits."""
import sys, os, json, struct
def b64(x): return struct.unpack("<Q", struct.pack("<d", float(x)))[0]
def b32(x): return struct.unpack("<I", struct.pack("<f", float(x)))[0]
def fb(b): return struct.unpack("<f", struct.pack("<I", b & 0xFFFFFFFF))[0]
INPUT_BOOLS = {"dayTime", "fairyLog", "savedAngler", "downedBoss2", "savedBartender"}
# the player flags Spawner.SetSpawnFlags / GetSpawnRate / GetSpawnArea read (height zones are not read)
PLAYER_OFF = {"ZoneCorrupt", "ZoneCrimson", "ZoneHallow", "ZoneJungle", "ZoneSnow", "ZoneGlowshroom", "ZoneMeteor", "ZoneGraveyard",
              "ZoneDungeon", "ZoneLihzhardTemple", "ZoneSandstorm", "ZoneTowerSolar", "ZoneTowerVortex", "ZoneTowerNebula",
              "ZoneTowerStardust", "ZoneOldOneArmy", "ZoneWaterCandle", "ZonePeaceCandle", "ZoneShadowCandle", "ZoneUndergroundDesert",
              "invis", "calmed", "sunflower", "anglerSetSpawnReduction", "enemySpawns", "scope"}
NOT_READ = {"GenuineParty", "ManualParty", "downedPlantBoss"}   # read only inside branches the model stops at (critters) or in SetSpawnFlags fields it does not use

def convert(path, out):
    d = json.load(open(path))
    st = {k.split(":")[1]: v for k, v in d["statics"].items()}
    g = {k.split(":")[1]: v for k, v in d["getters"].items()}
    L = ["# %s - %s" % (d["scenario"], d["source"])]
    L.append("world %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d" % (
        st["maxTilesX"], st["maxTilesY"], b64(st["worldSurface"]), b64(st["rockLayer"]), g["get_UnderworldLayer"], st["spawnTileX"],
        g["get_sWidth"], g["get_sHeight"], int(st["dayTime"]), b64(st["time"]), b32(st["windSpeedTarget"]),
        st["defaultSpawnRate"], st["defaultMaxSpawns"], st["spawnSpaceX"], st["spawnSpaceY"], st["oceanDistance"], st["beachDistance"],
        st["stinkBugChance"], st["butterflyChance"], st["goldCritterChance"], int(st["fairyLog"]), int(st["savedAngler"]),
        int(st["downedBoss2"] and not st["savedBartender"]), int(g["get_isThereAWorldSurface"]), int(g["get_expertMode"])))
    L.append("box %d %d %d %d" % tuple(d["box"]))
    L.append("afk %d" % st["AFKTimeNeededForNoWormSpawns"])
    L.append("npcs" + "".join(" %d" % t for t in d.get("active_npc_types", [])))
    assert not d["active_npcs_before"], "the fixture has no NPCs; NPC types are not captured"
    L.append("otherplayers %d" % int(any(i != d["player"]["whoAmI"] for i in d["players_active"])))
    for k, v in sorted(st.items()):
        if isinstance(v, bool) and k not in INPUT_BOOLS and k not in NOT_READ: L.append("off %s %d" % (k, int(v)))
    for k in ("get_IsJourneyMode", "get_IsItAHappyWindyDay", "get_expertMode"): L.append("off %s %d" % (k[4:], int(g[k])))
    L.append("off invasionType!=0 %d" % int(st["invasionType"] != 0))
    L.append("off wofNPCIndex>=0 %d" % int(st["wofNPCIndex"] >= 0))
    L.append("off netMode!=0 %d" % int(st["netMode"] != 0))
    arrays = {k.split(":")[1]: v for k, v in d["arrays"].items()}
    for name, key in (("tileSolid", "tileSolid"), ("tileSolidTop", "tileSolidTop"), ("wallHouse", "wallHouse"),
                      ("inherit", "InheritTypeOfTileBelowForNPCSpawning"), ("desertWalls", "AllowsUndergroundDesertEnemiesToSpawn")):
        v = arrays[key]; n = [x for x in v if isinstance(x, list)][0][1]
        L.append("set %s %d%s" % (name, n, "".join(" %d" % i for i in sorted(x for x in v if not isinstance(x, list)))))
    for k, t in sorted(d["tiles"].items(), key=lambda kv: tuple(map(int, kv[0].split(",")))):
        x, y = map(int, k.split(","))
        typ, act, half, inact, slope, liq, lt, wall = t
        L.append("tile %d %d %d %d %d %d %d %d" % (x, y, typ, act, inact, liq, lt, wall))
    p = d["player"]
    L.append("player %d %d %d %d %d %d %d %d %d %d %d" % (p["whoAmI"], int(p["active"]), int(p["dead"]), p["position"][0] & 0xFFFFFFFF,
             p["position"][1] & 0xFFFFFFFF, p["width"], p["height"], p["luck"] & 0xFFFFFFFF, p["nearbyActiveNPCs"] & 0xFFFFFFFF,
             int(p["townNPCs"]), p["inv%d" % p["selectedItem"]]))
    L.append("pafk %d" % p["afkCounter"])
    for k, v in sorted(p.items()):
        if k in PLAYER_OFF and isinstance(v, bool):
            L.append("poff %s %d" % (k, int(v)))
    for a in d["attempts"]:
        sp = a["spawned"]
        if sp:
            s = sp[0]; x = fb(s["position"][0]) + s["width"] / 2.0; y = fb(s["position"][1]) + s["height"]
            assert x == int(x) and y == int(y), (a["seed"], x, y)      # NewNPC takes int X, Y: Bottom is integral
            spawned = "spawned %d %d %d %d" % (len(sp), s["netID"], int(x), int(y))
        else: spawned = "spawned 0"
        L.append("attempt %d %d %s" % (a["seed"], a["draws"], spawned))
        L.append("rng" + "".join(" %d" % v for v in a["rng_after"]))
    open(out, "w").write("\n".join(L) + "\n")
    return len(d["attempts"])

if __name__ == "__main__":
    for path in sys.argv[1:]:
        out = path[:-5] + ".txt"; n = convert(path, out); print("wrote", out, n, "attempts")
