#!/usr/bin/env python3
"""Initial states of the birds (74, 297) of the continuous seed-42 Guide run, in the order they spawn.

usage: bird_capture.py NAME LAST_FRAME FRAME [FRAME ...]

Same fixture and frame order as critter_capture.py (complete seed42 small world, Guide and Old Man kept, Player.Spawn
+ scene scan, one scene scan per frame, Main._gameUpdateCount stepped, player kept immune, Main.DoUpdateInWorld_Inner
order), the NPC stage run as is (Main.instance.UpdateWorld_NPCs). At every listed FRAME it records, for NPC slots 0 … 15:
  S   after the spawn stage: every NPC / Entity field (critter_capture.full), i.e. the bird as NPC.NewNPC left it
  N   after the NPC stage: the same, i.e. the bird after its first UpdateNPC (same frame)
plus the "UpdateNPCs" stream table before and after the stage and Main.npcFrameCount."""
import sys
from fullworld import *
from critter_capture import full, key, PER_FRAME

SNAP = range(16)

def build(name, last, frames):
    s = CStream()
    world = os.path.join(WORK, name + ".wld"); shutil.copyfile(SOURCE, world); os.chmod(world, 0o644)
    base(s, world)
    s.callm2("seed", "sfield", "get_Seed", [], ret="i32", static_type="Terraria.Main", static_field="ActiveWorldFileData")
    s.new_player(); s.register(WHO); s.setf("player", "active", "bool", True)
    s.spawn(1); s.setf("Main", "myPlayer", "i32", WHO)
    player_reg(s); s.callm2("spawnscan", "reg", "UpdateSceneMetrics", [])
    player_reg(s); s.callm2("spawnbiomes", "reg", "UpdateBiomes", [])
    s.dump_arr("arr:Terraria.Main:npcFrameCount", "Terraria.Main", "npcFrameCount", "int")
    for t, m, kd in (("Terraria.NPC", "get_sWidth", "i32"), ("Terraria.NPC", "get_sHeight", "i32")):
        s.callm2("get:%s:%s" % (t, m), "static", m, [], ret=kd, static_type=t)
    for t, f, kd in (("Terraria.NPC", "activeTime", "i32"), ("Terraria.Main", "dedServ", "bool")):
        s.gets("st:%s:%s" % (t, f), t, f, kd)
    for k in range(1, last + 1):
        s.b += bytes([84]) + bstr("Terraria.Main, TerrariaServer") + bstr("_gameUpdateCount") + struct.pack("<i", GUC0 + k)
        s.swap("UpdatePlayers"); s.calli("Update", WHO)
        if k in frames: key(s, "f%d.P" % k)
        s.swap("SpawnNPCs"); s.callm("sp", "maininst", "UpdateWorld_SpawnNPCs", [])
        s.setf("player", "immune", "bool", True); s.setf("player", "immuneTime", "i32", 60)
        if k in frames:
            for i in SNAP: full(s, "f%d.S.n%d." % (k, i), i)
            for t, f, kd in PER_FRAME: s.gets("f%d.T.%s:%s" % (k, t, f), t, f, kd)
        s.swap("UpdateNPCs")
        if k in frames: rng_capture(s, "f%d.n0." % k)
        s.callm("un", "maininst", "UpdateWorld_NPCs", [])
        if k in frames:
            rng_capture(s, "f%d.n1." % k)
            for i in SNAP: full(s, "f%d.N.n%d." % (k, i), i)
        s.swap("UpdateTime"); s.callm("ut", "maininst", "UpdateWorld_Time", [])
        player_reg(s); s.callm2("f%d.scan" % k, "reg", "UpdateSceneMetrics", [])
    return s, world

if __name__ == "__main__":
    name, last = sys.argv[1], int(sys.argv[2])
    frames = set(int(a) for a in sys.argv[3:])
    s, world = build(name, last, frames)
    res, log = run_named(name, s)
    os.remove(world)
    flat = {}
    for t, v in res:
        if isinstance(v, dict) and "ret" in v: v = v["ret"]
        flat[t] = v
    json.dump(dict(last=last, frames=sorted(frames), flat=flat), open(os.path.join(WORK, name + ".json"), "w"))
    for k in sorted(frames):
        new = [i for i in SNAP if flat["f%d.S.n%d.active" % (k, i)] and not flat["f%d.P.n%d.active" % (k, i)]]
        print(k, "new slots", [(i, flat["f%d.S.n%d.type" % (k, i)]) for i in new])
