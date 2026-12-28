#!/usr/bin/env python3
"""Continuous natural spawning on the complete seed42 small world (Guide and Old Man kept), vanilla 1.4.5.8 host.

usage: fullworld.py NAME FRAMES [--myplayer-before-spawn] [--scan] [--spawn-scan]
Setup: private world copy; Main.rand is set to new UnifiedRandom(LOAD_SEED) right before the world load so the per-day critter
chances drawn by NPC.setFireFlyChance at load are reproducible; player 1 = new Player, Player.Spawn(1), myPlayer = 1.
No NPC is removed.  The SpawnNPC stream is left to SwapRandom: its first use creates new UnifiedRandom(world seed).

Per frame, in DoUpdateInWorld_Inner order (stages that touch spawning; gores/projectiles/items/dust/worldgen/net skipped):
  SwapRandom("UpdatePlayers"); Main.player[1].Update(1)               -> record player / statics / NPC slots ("P")
  SwapRandom("SpawnNPC") [read the stream before]; SwapRandom("SpawnNPCs"); Main.UpdateWorld_SpawnNPCs(); [read after]
                                                                       -> record NPC slots ("S")
  player.immune = true, immuneTime = 60 (fixture: no Player.Hurt, whose CombatText needs client fonts)
  SwapRandom("UpdateNPCs"); Main.instance.UpdateWorld_NPCs()            -> record NPC slots ("N")
  SwapRandom("UpdateTime"); Main.instance.UpdateWorld_Time()
  --scan: Main.player[1].UpdateSceneMetrics() (stands in for the lighting-driven Main.UpdateSceneMetrics of the desktop client)
Writes work/NAME.json."""
import sys
from forestlib import *
from placelib import draws_between
import uni

LOAD_SEED = 20261117
GUC0 = 65536          # Main._gameUpdateCount after the load in this host (read back as gameUpdateCount0)
NPCF = [("active", "bool"), ("netID", "i32"), ("townNPC", "bool"), ("position", "vec2"), ("width", "i32"), ("height", "i32")]
NPCA = [("ai", 0), ("ai", 2)]
PF = [("position", "vec2"), ("active", "bool"), ("dead", "bool"), ("luck", "f32"), ("nearbyActiveNPCs", "f32"), ("width", "i32"),
      ("height", "i32"), ("invis", "bool"), ("calmed", "bool"), ("sunflower", "bool"), ("anglerSetSpawnReduction", "bool"),
      ("enemySpawns", "bool"), ("scope", "bool"), ("afkCounter", "i32")]
ZONES2 = ["ZoneCorrupt", "ZoneCrimson", "ZoneHallow", "ZoneJungle", "ZoneSnow", "ZoneGlowshroom", "ZoneMeteor", "ZoneGraveyard",
          "ZoneDungeon", "ZoneLihzhardTemple", "ZoneSandstorm", "ZoneTowerSolar", "ZoneTowerVortex", "ZoneTowerNebula",
          "ZoneTowerStardust", "ZoneOldOneArmy", "ZoneWaterCandle", "ZonePeaceCandle", "ZoneShadowCandle", "ZoneUndergroundDesert"]
FRAME_STATICS = [("Terraria.Main", "time", "f64"), ("Terraria.Main", "dayTime", "bool"), ("Terraria.Main", "windSpeedTarget", "f32"),
                 ("Terraria.Main", "raining", "bool"), ("Terraria.Main", "slimeRain", "bool"), ("Terraria.Main", "bloodMoon", "bool"),
                 ("Terraria.Main", "eclipse", "bool"), ("Terraria.Main", "invasionType", "i32")]
BOX = (1960, 220, 2240, 420)
SLOTS = range(40)          # canary: slot 39 must stay inactive (checked after the run)

def base(s, world):
    s.info(); s.setf("Main", "dedServ", "bool", True); s.new_main()
    s.callstatic("Terraria.Lang", "InitializeLegacyLocalization"); s.callmain("Initialize")
    s.seed(LOAD_SEED)                                   # Main.rand used by the world load (setFireFlyChance, ...)
    s.set_world(os.path.abspath(world)); s.callstatic("Terraria.WorldGen", "serverLoadWorldCallBack")
    s.setf("Main", "netMode", "i32", 0)
    from droplib import client_init
    client_init(s)

def npcs(s, p, fields=NPCF, arrs=NPCA):
    for i in SLOTS:
        for f, k in fields: npc_reg(s, i); regf(s, f); regval(s, "%s.n%d.%s" % (p, i, f), k)
        for f, j in arrs: npc_reg(s, i); regf(s, f); regidx(s, j); regval(s, "%s.n%d.%s%d" % (p, i, f, j), "f32")

def player_frame(s, p):
    for f, k in PF: player_reg(s); regf(s, f); regval(s, "%s.pl.%s" % (p, f), k)
    player_reg(s); regf(s, "townNPCs"); regstr(s, p + ".pl.townNPCs")
    for z in ZONES2: player_reg(s); s.callm2("%s.pl.%s" % (p, z), "reg", "get_" + z, [], ret="bool")
    for t, f, k in FRAME_STATICS: s.gets("%s.st.%s" % (p, f), t, f, k)
    s.gets(p + ".st.noSpawnCycle", "Terraria.NPC", "noSpawnCycle", "bool")       # set by NPC.CheckActive / checkDead last frame
    s.callm2(p + ".st.IsItAHappyWindyDay", "static", "get_IsItAHappyWindyDay", [], ret="bool", static_type="Terraria.Main")

def build(name, frames, early_my, scan, spawn_scan):
    s = CStream()
    world = os.path.join(WORK, name + ".wld"); shutil.copyfile(SOURCE, world); os.chmod(world, 0o644)
    base(s, world)
    s.callm2("seed", "sfield", "get_Seed", [], ret="i32", static_type="Terraria.Main", static_field="ActiveWorldFileData")
    npcs(s, "load")
    s.new_player(); s.register(WHO); s.setf("player", "active", "bool", True)
    if early_my: s.setf("Main", "myPlayer", "i32", WHO)
    player_reg(s); regf(s, "townNPCs"); regstr(s, "prespawn.townNPCs")
    s.spawn(1)
    s.setf("Main", "myPlayer", "i32", WHO)
    if spawn_scan:
        # what Player.Spawn does on the desktop after the camera fade (UpdateBiomesIfMovedEnoughForBlackFade, IL_0399):
        # UpdateSceneMetrics + UpdateBiomes; the dedicated host cannot run the camera part (Lighting.Clear is client-only)
        player_reg(s); s.callm2("spawnscan", "reg", "UpdateSceneMetrics", [])
        player_reg(s); s.callm2("spawnbiomes", "reg", "UpdateBiomes", [])
    player_frame(s, "spawned")
    # everything the CIL interpreter / Lean replay reads (same lists as capture.py), dumped once: no stage that runs here
    # changes tiles (WorldGen updates are skipped) and the per-frame statics are re-read every frame
    needs = json.load(open(os.path.join(HERE, "needs.json")))
    for t, f, k in needs["statics"]:
        if k in ("u16", "i16"): sf2reg(s, t, f); regstr(s, "st:%s:%s" % (t, f))
        else: s.gets("st:%s:%s" % (t, f), t, f, k)
    for t, m, k in needs["getters"]: s.callm2("get:%s:%s" % (t, m), "static", m, [], ret=k, static_type=t)
    for t, f, k in needs["arrays"]: s.dump_arr("arr:%s:%s" % (t, f), t, f, k)
    player_capture(s, "p0.")
    s.dump2("tiles", *BOX)
    s.swap("SpawnNPC"); rng_capture(s, "stream0.")
    sf2reg(s, "Terraria.Main", "_gameUpdateCount"); regstr(s, "gameUpdateCount0")
    for k in range(1, frames + 1):
        # DoUpdateInWorld_Inner IL_0007: Main._gameUpdateCount++ (SceneMetrics.Scan skips a second scan in the same
        # update count at the same centre, so without this the per-frame scan below would never refresh)
        if scan: s.b += bytes([84]) + bstr("Terraria.Main, TerrariaServer") + bstr("_gameUpdateCount") + struct.pack("<i", GUC0 + k)
        s.swap("UpdatePlayers"); s.calli("Update", WHO)
        player_frame(s, "f%d.P" % k); npcs(s, "f%d.P" % k, [("active", "bool"), ("netID", "i32")], [])
        s.swap("SpawnNPC"); rng_capture(s, "f%d.r0." % k)
        s.swap("SpawnNPCs"); s.callm("sp", "maininst", "UpdateWorld_SpawnNPCs", [])
        s.swap("SpawnNPC"); rng_capture(s, "f%d.r1." % k)
        npcs(s, "f%d.S" % k)
        # fixture: the player is kept immune so slime contact never calls Player.Hurt (CombatText needs client fonts);
        # this removes contact damage and knockback, nothing the spawn stage reads except through the player's position
        s.setf("player", "immune", "bool", True); s.setf("player", "immuneTime", "i32", 60)
        s.swap("UpdateNPCs"); s.callm("un", "maininst", "UpdateWorld_NPCs", [])
        npcs(s, "f%d.N" % k, [("active", "bool"), ("netID", "i32")])
        s.swap("UpdateTime"); s.callm("ut", "maininst", "UpdateWorld_Time", [])
        if scan: player_reg(s); s.callm2("f%d.scan" % k, "reg", "UpdateSceneMetrics", [])
    return s, world

if __name__ == "__main__":
    name, frames = sys.argv[1], int(sys.argv[2])
    s, world = build(name, frames, "--myplayer-before-spawn" in sys.argv, "--scan" in sys.argv, "--spawn-scan" in sys.argv)
    res, log = run_named(name, s)
    os.remove(world)
    flat = {}
    for t, v in res:
        if isinstance(v, dict) and "ret" in v: v = v["ret"]
        if t.startswith("st:") and isinstance(v, str): v = int(v)
        flat[t] = v
    tiles = flat.pop("tiles")
    cells = cells2(tiles, *BOX)
    flat["tiles"] = {"%d,%d" % k: [c["type"], int(c["active"]), int(c["half"]), int(c["inActive"]), c["slope"], c["liquid"], c["liquidType"], c["wall"]]
                     for k, c in cells.items() if c["active"] or c["wall"] or c["liquid"]}
    assert not any(flat.get("f%d.S.n39.active" % k) for k in range(1, frames + 1)), "NPC slot 39 used: widen SLOTS"
    json.dump(dict(frames=frames, box=list(BOX), flat=flat), open(os.path.join(WORK, name + ".json"), "w"))
    assert flat["gameUpdateCount0"] == str(GUC0), flat["gameUpdateCount0"]
    print("world seed", flat["seed"], "townNPCs before spawn", flat["prespawn.townNPCs"], "after spawn", flat["spawned.pl.townNPCs"])
    print("load NPCs", [(i, flat["load.n%d.netID" % i], flat["load.n%d.position" % i]) for i in SLOTS if flat["load.n%d.active" % i]])
    print("stream0 == UnifiedRandom(seed)?", [flat["stream0.rng%d" % i] for i in range(56)] == uni.UnifiedRandom(flat["seed"]).seed)
    inext = 0; prev = [flat["stream0.rng%d" % i] for i in range(56)]
    for k in range(1, frames + 1):
        a = [flat["f%d.r0.rng%d" % (k, i)] for i in range(56)]; b = [flat["f%d.r1.rng%d" % (k, i)] for i in range(56)]
        assert a == prev, "the SpawnNPC stream moved outside the spawn stage (frame %d)" % k
        n, inext = draws_between(inext, a, b); prev = b
        if k <= 5 or n != 1: print(k, "time", flat["f%d.P.st.time" % k], "townNPCs", flat["f%d.P.pl.townNPCs" % k], "draws", n)
