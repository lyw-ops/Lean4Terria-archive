"""Forest natural-spawn capture helpers (vanilla 1.4.5.8 NPC.SpawnNPC through the private Mono host).

Fixture: a private copy of the seed42 small world is loaded by the dedicated-server code path; Main.npc is left exactly
as the world file loads it (town NPCs).  One player (Main.player[1], myPlayer = 1) is spawned non-locally with
Player.Spawn(1) at the world spawn point; Player.Update is never run.  Main.dayTime / time / raining / wind are written,
Main.rand is replaced by new UnifiedRandom(seed) (op SEEDRAND) and NPC.SpawnNPC() is called once.
In the real frame Main.UpdateWorld_SpawnNPCs runs it under Main.SwapRandom("SpawnNPC") - a stream created as
new UnifiedRandom(worldSeed) on first use; here the stream is simply the seeded Main.rand."""
import os, struct, json, shutil, hashlib
from slimelib import *            # setup(), npc_reg, player_reg, regval, rng_capture, sha, ...

PLAYER_F = [("active", "bool"), ("dead", "bool"), ("position", "vec2"), ("width", "i32"), ("height", "i32"),
            ("luck", "f32"), ("nearbyActiveNPCs", "f32"), ("afkCounter", "i32"), ("statLifeMax", "i32"),
            ("scope", "bool"), ("insideUnbreakableWalls", "bool"), ("whoAmI", "i32")]
ZONES = ["ZoneCorrupt", "ZoneCrimson", "ZoneHallow", "ZoneJungle", "ZoneSnow", "ZoneGlowshroom", "ZoneMeteor", "ZoneGraveyard",
         "ZoneDungeon", "ZoneLihzhardTemple", "ZoneSandstorm", "ZoneTowerSolar", "ZoneTowerVortex", "ZoneTowerNebula",
         "ZoneTowerStardust", "ZoneOldOneArmy", "ZoneWaterCandle", "ZonePeaceCandle", "ZoneShadowCandle", "ZoneBeach",
         "ZoneDesert", "ZoneUndergroundDesert", "ZoneOverworldHeight", "ZoneDirtLayerHeight", "ZoneRockLayerHeight",
         "ZoneSkyHeight", "ZoneUnderworldHeight", "ZoneRain"]
STATICS = [("Terraria.Main", f, k) for f, k in [
    ("maxTilesX", "i32"), ("maxTilesY", "i32"), ("spawnTileX", "i32"), ("spawnTileY", "i32"), ("worldSurface", "f64"),
    ("rockLayer", "f64"), ("dayTime", "bool"), ("time", "f64"), ("raining", "bool"), ("slimeRain", "bool"), ("bloodMoon", "bool"),
    ("eclipse", "bool"), ("pumpkinMoon", "bool"), ("snowMoon", "bool"), ("invasionType", "i32"), ("hardMode", "bool"),
    ("halloween", "bool"), ("xMas", "bool"), ("remixWorld", "bool"), ("getGoodWorld", "bool"), ("drunkWorld", "bool"),
    ("tenthAnniversaryWorld", "bool"), ("dontStarveWorld", "bool"), ("notTheBeesWorld", "bool"), ("noTrapsWorld", "bool"),
    ("zenithWorld", "bool"), ("dualDungeonsSeed", "bool"), ("netMode", "i32"), ("dedServ", "bool"),
    ("windSpeedTarget", "f32"), ("windSpeedCurrent", "f32"), ("maxNPCs", "i32"), ("myPlayer", "i32"), ("moonPhase", "i32"),
    ]] + [("Terraria.NPC", f, k) for f, k in [
    ("defaultSpawnRate", "i32"), ("defaultMaxSpawns", "i32"), ("safeRangeX", "i32"), ("safeRangeY", "i32"),
    ("noSpawnCycle", "bool"), ("fireFlyChance", "i32"), ("fireFlyFriendly", "i32"),
    ("butterflyChance", "i32"), ("downedBoss1", "bool"), ("downedGoblins", "bool"), ("downedSlimeKing", "bool"),
    ("MoonLordFightingDistance", "i32")]]

def statics(s, p):
    for t, f, k in STATICS: s.gets(p + f, t, f, k)
    for t, m in (("Terraria.NPC", "get_sWidth"), ("Terraria.NPC", "get_sHeight"), ("Terraria.Main", "get_GameMode"),
                 ("Terraria.Main", "get_expertMode"), ("Terraria.Main", "get_IsItAHappyWindyDay"), ("Terraria.Main", "get_IsJourneyMode"),
                 ("Terraria.NPC", "get_TooWindyForButterflies")):
        s.callm2(p + m[4:], "static", m, [], ret="bool" if m.startswith(("get_expert", "get_Is", "get_Too")) else "i32", static_type=t)

def player_capture(s, p):
    extra = json.load(open(os.path.join(HERE, "needs.json"))).get("player", [])
    for f, k in extra: player_reg(s); regf(s, f); regval(s, p + "pl." + f, k)
    for f, k in PLAYER_F: player_reg(s); regf(s, f); regval(s, p + "pl." + f, k)
    for z in ZONES: player_reg(s); s.callm2(p + "pl." + z, "reg", "get_" + z, [], ret="bool")
    player_reg(s); regf(s, "townNPCs"); regstr(s, p + "pl.townNPCs")
    for i in range(10): player_reg(s); regf(s, "inventory"); regidx(s, i); regf(s, "type"); regval(s, p + "pl.inv%d" % i, "i32")
    for i in range(3): player_reg(s); regf(s, "armor"); regidx(s, i); regf(s, "type"); regval(s, p + "pl.armor%d" % i, "i32")
    for j in range(3):                                   # equipment loadouts: armor slots 0..2 (GetEffectiveArmor may share favorited ones)
        for i in range(3):
            player_reg(s); regf(s, "Loadouts"); regidx(s, j); regf(s, "Armor"); regidx(s, i); regf(s, "type"); regval(s, p + "pl.loadout%d.armor%d" % (j, i), "i32")
    player_reg(s); s.callm2(p + "pl.selectedItem", "reg", "get_selectedItem", [], ret="i32")

def npcs_capture(s, p, slots=range(200)):
    for i in slots:
        for f, k in (("active", "bool"), ("type", "i32"), ("netID", "i32"), ("townNPC", "bool"), ("position", "vec2"),
                     ("width", "i32"), ("height", "i32"), ("npcSlots", "f32"), ("target", "i32"), ("life", "i32")):
            npc_reg(s, i); regf(s, f); regval(s, "%snpc%d.%s" % (p, i, f), k)
