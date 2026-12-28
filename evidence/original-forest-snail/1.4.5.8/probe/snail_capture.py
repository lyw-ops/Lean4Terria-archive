#!/usr/bin/env python3
"""The Guide-path bunny (type 46) of the continuous seed-42 run, frame by frame inside the shared NPC stream.

usage: critter_capture.py NAME LAST_FRAME (replica|original) [WATCH_SLOT]
Frames 1 .. LAST_FRAME of the desktop fixture of the forest-spawn workspace (complete seed42 small world with the Guide and
the Old Man, Player.Spawn + scene scan, one scene scan per frame, Main._gameUpdateCount stepped, player kept immune), in
Main.DoUpdateInWorld_Inner order.  From frame FIRST (148, the frame the bunny spawns) on, every frame records:
  S   after the spawn stage: the bunny (WATCH_SLOT, default 2) in full, the SpawnNPC stream
  N   the NPC stage, either
        original: Main.instance.UpdateWorld_NPCs() as is, or
        replica:  the same method step by step (IL_0000 … IL_0230): player.nearbyActiveNPCs = 0, CheckBossIndexes,
                  sittingManager/sleepingManager.ClearNPCAnchors, NPC.taxCollector = false, NPC.ClearFoundActiveNPCs,
                  NPC.UpdateFoundActiveNPCs, FixExploitManEaters.Update, BestiaryTracker.Sights.ScanWorldForFinds,
                  NPCDamageTracker.Update, then Main.npc[i].UpdateNPC(i) for i = 0 … 199, with the "UpdateNPCs" stream table,
                  the bunny in full and player.nearbyActiveNPCs read right before and right after slot WATCH_SLOT
      and in both variants, after the stage: the "UpdateNPCs" stream table and every watched slot's key fields.
The replica is only trusted where its end-of-stage tables and NPC states equal the original's (critter_compare.py)."""
import sys
from fullworld import *
from slimelib import npc_capture, NPC_F, NPC_ARR, NPC_SUB

FIRST = 3828
BOX = (1900, 220, 2320, 420)
SLOTS = range(40)
# AI_007 / critter fields on top of the green-slime list (slimelib.NPC_F)
EXTRA = [("homeTileX", "i32"), ("homeTileY", "i32"), ("homeless", "bool"), ("dontTakeDamage", "bool"), ("catchItem", "str"),
         ("stairFall", "bool"), ("closeDoor", "bool"), ("doorX", "i32"), ("doorY", "i32"), ("friendlyRegen", "i32"),
         ("lifeRegen", "i32"), ("shimmerTransparency", "f32"), ("npcSlots", "f32")]
PER_FRAME = [("Terraria.Main", "time", "f64"), ("Terraria.Main", "dayTime", "bool"), ("Terraria.Main", "windSpeedCurrent", "f32"),
             ("Terraria.Main", "windSpeedTarget", "f32"), ("Terraria.Main", "raining", "bool"), ("Terraria.Main", "cloudAlpha", "f32"),
             ("Terraria.Main", "maxRaining", "f32"), ("Terraria.NPC", "offSetDelayTime", "i32"), ("Terraria.Main", "numClouds", "i32")]
KEY = [("active", "bool"), ("netID", "i32"), ("position", "vec2"), ("velocity", "vec2"), ("direction", "i32"), ("timeLeft", "i32")]
KEYA = [("ai", 0), ("ai", 1), ("ai", 2), ("ai", 3)]

# every instance field of Terraria.NPC and Terraria.Entity (il/npc_fields.json, from the assembly metadata): exact bits for
# bool / int / float / byte / Vector2, ToString for the rest; arrays element-wise where the update can read them
FIELDS = json.load(open(os.path.join(HERE, "il", "npc_fields.json")))
VEC2 = {"position", "velocity", "oldPosition", "oldVelocity", "netOffset"}
ARRAYS = {"ai": ("f32", 4), "localAI": ("f32", 4), "buffType": ("i32", 20), "buffTime": ("i32", 20), "oldRot": ("f32", 10), "oldPos": ("vec2", 10)}
SKIP_ARR = {"buffImmune", "playerNetSyncState"}
def full(s, p, slot):
    for owner in ("Terraria.Entity", "Terraria.NPC"):
        for f, k in FIELDS[owner]:
            if k.startswith("arr:"):
                if f in ARRAYS:
                    kk, n = ARRAYS[f]
                    for j in range(n): npc_reg(s, slot); regf(s, f); regidx(s, j); regval(s, "%s%s%d" % (p, f, j), kk)
                elif f in ("immune", "playerInteraction"):
                    for j in range(256): npc_reg(s, slot); regf(s, f); regidx(s, j); regval(s, "%s%s%d" % (p, f, j), "i32" if f == "immune" else "bool")
                continue
            npc_reg(s, slot); regf(s, f)
            if f in VEC2: regval(s, p + f, "vec2")
            elif k in ("bool", "i32", "f32", "u8"): regval(s, p + f, k)
            elif f in ("frame", "targetRect"):
                for sub in ("X", "Y", "Width", "Height"):
                    npc_reg(s, slot); regf(s, f); regf(s, sub); regval(s, "%s%s.%s" % (p, f, sub), "i32")
            elif k == "class": continue
            elif k == "f64": s.callm2(p + f, "reg", "ToString", [("str", "R")], ret="str")     # round-trip format: exact
            else: regstr(s, p + f)

def key(s, p):
    for i in SLOTS:
        for f, k in KEY: npc_reg(s, i); regf(s, f); regval(s, "%s.n%d.%s" % (p, i, f), k)
        for f, j in KEYA: npc_reg(s, i); regf(s, f); regidx(s, j); regval(s, "%s.n%d.%s%d" % (p, i, f, j), "f32")

def replica(s, k, watch):
    p = "f%d.R." % k
    player_reg(s); regsetf(s, "nearbyActiveNPCs", "f32", 0.0)        # IL_0004 (only player 1 is active)
    s.callm2("cbi", "static", "CheckBossIndexes", [], static_type="Terraria.Main")
    sf2reg(s, "Terraria.Main", "sittingManager"); s.callm2("ca1", "reg", "ClearNPCAnchors", [])
    sf2reg(s, "Terraria.Main", "sleepingManager"); s.callm2("ca2", "reg", "ClearNPCAnchors", [])
    sets(s, "Terraria.NPC", "taxCollector", "bool", False)
    s.callm2("cf", "static", "ClearFoundActiveNPCs", [], static_type="Terraria.NPC")
    s.callm2("uf", "static", "UpdateFoundActiveNPCs", [], static_type="Terraria.NPC")
    s.callm2("fx", "static", "Update", [], static_type="Terraria.GameContent.FixExploitManEaters")
    sf2reg(s, "Terraria.Main", "BestiaryTracker"); regf(s, "Sights"); s.callm2("bs", "reg", "ScanWorldForFinds", [])
    s.callm2("dt", "static", "Update", [], static_type="Terraria.GameContent.NPCDamageTracker")
    # IL_0073 … IL_01bb: values that would change the stage; read so the comparison can rule them out
    for t, f, kd in (("Terraria.NPC", "offSetDelayTime", "i32"), ("Terraria.Main", "afterPartyOfDoom", "bool"),
                     ("Terraria.NPC", "brainOfGravity", "i32")):
        s.gets(p + "st." + f, t, f, kd)
    for i in range(200):
        if i == watch:
            rng_capture(s, p + "u0."); full(s, p + "b0.", watch); key(s, p + "k0")
            for f, kd in json.load(open(os.path.join(HERE, "needs2.json"))).get("others", []):
                for j in range(16):
                    if j == watch: continue
                    npc_reg(s, j); regf(s, f)
                    if kd in ("bool", "i32", "f32", "u8"): regval(s, "%sk0.n%d.%s" % (p, j, f), kd)
                    elif kd == "vec2": regval(s, "%sk0.n%d.%s" % (p, j, f), "vec2")
                    else: regstr(s, "%sk0.n%d.%s" % (p, j, f))
            player_reg(s); regf(s, "nearbyActiveNPCs"); regval(s, p + "near0", "f32")
        npc_reg(s, i); s.callm2("u", "reg", "UpdateNPC", [("i32", i)])
        if i == watch:
            rng_capture(s, p + "u1."); full(s, p + "b1.", watch)
            player_reg(s); regf(s, "nearbyActiveNPCs"); regval(s, p + "near1", "f32")
    sets(s, "Terraria.Main+CurrentFrameFlags", "AnyActiveBossNPC", "bool", False)   # IL_0230 (no boss / danger NPC here)

def build_c(name, last, mode, watch):
    s = CStream()
    world = os.path.join(WORK, name + ".wld"); shutil.copyfile(SOURCE, world); os.chmod(world, 0o644)
    base(s, world)
    s.callm2("seed", "sfield", "get_Seed", [], ret="i32", static_type="Terraria.Main", static_field="ActiveWorldFileData")
    s.new_player(); s.register(WHO); s.setf("player", "active", "bool", True)
    s.spawn(1); s.setf("Main", "myPlayer", "i32", WHO)
    player_reg(s); s.callm2("spawnscan", "reg", "UpdateSceneMetrics", [])
    player_reg(s); s.callm2("spawnbiomes", "reg", "UpdateBiomes", [])
    needs = json.load(open(os.path.join(HERE, "needs.json")))
    for t, f, k in needs["statics"]:
        if k in ("u16", "i16"): sf2reg(s, t, f); regstr(s, "st:%s:%s" % (t, f))
        else: s.gets("st:%s:%s" % (t, f), t, f, k)
    for t, m, k in needs["getters"]: s.callm2("get:%s:%s" % (t, m), "static", m, [], ret=k, static_type=t)

    for t, f, k in needs["arrays"]: s.dump_arr("arr:%s:%s" % (t, f), t, f, k)
    s.dump2("tiles", *BOX)
    s.swap("SpawnNPC"); rng_capture(s, "stream0.")
    s.swap("UpdateNPCs"); rng_capture(s, "npcstream0.")
    for k in range(1, last + 1):
        s.b += bytes([84]) + bstr("Terraria.Main, TerrariaServer") + bstr("_gameUpdateCount") + struct.pack("<i", GUC0 + k)
        s.swap("UpdatePlayers"); s.calli("Update", WHO)
        if k >= FIRST:
            player_frame(s, "f%d.P" % k)
            for ent in json.load(open(os.path.join(HERE, "needs2.json"))).get("player", []):
                f, kd = ent[0], ent[1]
                if kd.startswith("arr:"):
                    for j in ent[2]:
                        player_reg(s); regf(s, f); regidx(s, j); regval(s, "f%d.P.pl.%s[%d]" % (k, f, j), kd[4:] if kd[4:] != "int" else "i32")
                    continue
                player_reg(s); regf(s, f)
                if kd in ("bool", "i32", "f32", "u8"): regval(s, "f%d.P.pl.%s" % (k, f), kd)
                elif kd == "vec2": regval(s, "f%d.P.pl.%s" % (k, f), "vec2")
                else: regstr(s, "f%d.P.pl.%s" % (k, f))
            for t, f, kd in FRAME_STATICS: pass
        s.swap("SpawnNPC")
        if k == FIRST: rng_capture(s, "f%d.s0." % k)
        s.swap("SpawnNPCs"); s.callm("sp", "maininst", "UpdateWorld_SpawnNPCs", [])
        s.swap("SpawnNPC"); rng_capture(s, "f%d.s1." % k)
        if k >= FIRST: full(s, "f%d.S.b." % k, watch); key(s, "f%d.S" % k)
        s.setf("player", "immune", "bool", True); s.setf("player", "immuneTime", "i32", 60)
        if k == FIRST:
            # every simple-typed static of the classes the NPC update touches (il/static_fields.json), as the NPC stage of
            # the first frame sees them ("st:" keys; the time-varying ones are re-read every frame as "fK.T.*")
            n2 = json.load(open(os.path.join(HERE, "needs2.json")))     # added by tools/autoneeds2.py from interpreter reports
            for t, f, kd in json.load(open(os.path.join(HERE, "il", "static_fields.json"))) + n2["statics"]:
                if kd in ("u8", "u16", "i16", "str", "i64", "u32"): sf2reg(s, t, f); regstr(s, "st:%s:%s" % (t, f))
                elif kd == "vec2": sf2reg(s, t, f); regval(s, "st:%s:%s" % (t, f), "vec2")
                else: s.gets("st:%s:%s" % (t, f), t, f, kd)
            for t, f, kd in n2["arrays"]: s.dump_arr("arr:%s:%s" % (t, f), t, f, kd)
            for t, m, kd in n2["getters"]: s.callm2("get:%s:%s" % (t, m), "static", m, [], ret=kd, static_type=t)
        if k >= FIRST:
            for t, f, kd in PER_FRAME: s.gets("f%d.T.%s:%s" % (k, t, f), t, f, kd)
            sf2reg(s, "Terraria.Main", "_gameUpdateCount"); regstr(s, "f%d.T.Terraria.Main:_gameUpdateCount" % k)
        s.swap("UpdateNPCs")
        rng_capture(s, "f%d.n0." % k)                      # every frame, so the stream cursor can be chained from frame 1
        if mode == "replica" and k >= FIRST: replica(s, k, watch)
        else: s.callm("un", "maininst", "UpdateWorld_NPCs", [])
        if k < FIRST: rng_capture(s, "f%d.n1." % k)
        if k >= FIRST:
            rng_capture(s, "f%d.n1." % k); key(s, "f%d.N" % k); full(s, "f%d.N.b." % k, watch)
            player_reg(s); regf(s, "nearbyActiveNPCs"); regval(s, "f%d.N.near" % k, "f32")
        s.swap("UpdateTime"); s.callm("ut", "maininst", "UpdateWorld_Time", [])
        player_reg(s); s.callm2("f%d.scan" % k, "reg", "UpdateSceneMetrics", [])
    return s, world

if __name__ == "__main__":
    name, last, mode = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    watch = int(sys.argv[4]) if len(sys.argv) > 4 else 2
    s, world = build_c(name, last, mode, watch)
    res, log = run_named(name, s)
    os.remove(world)
    flat = {}
    for t, v in res:
        if isinstance(v, dict) and "ret" in v: v = v["ret"]
        if t.startswith("st:") and isinstance(v, str): v = int(v)
        flat[t] = v
    cells = cells2(flat.pop("tiles"), *BOX)
    flat["tiles"] = {"%d,%d" % k: [c["type"], int(c["active"]), int(c["half"]), int(c["inActive"]), c["slope"], c["liquid"], c["liquidType"], c["wall"], c["frameX"], c["frameY"], c["color"]]
                     for k, c in cells.items() if c["active"] or c["wall"] or c["liquid"]}
    json.dump(dict(last=last, first=FIRST, mode=mode, watch=watch, box=list(BOX), flat=flat), open(os.path.join(WORK, name + ".json"), "w"))
    import struct as _s
    fb = lambda b: _s.unpack('<f', _s.pack('<I', b & 0xffffffff))[0]
    print(name, "seed", flat["seed"], "bunny after spawn stage", flat["f%d.S.b.netID" % FIRST], [fb(x) for x in flat["f%d.S.b.position" % FIRST]],
          "after first NPC stage", [fb(x) for x in flat["f%d.N.b.position" % FIRST]], "ai", [fb(flat["f%d.N.b.ai%d" % (FIRST, j)]) for j in range(4)])
