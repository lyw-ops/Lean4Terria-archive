"""Green Slime (netID -3) capture helpers: vanilla 1.4.5.8 NPC.UpdateNPC frames through the private Mono host.

Fixture: a private copy of the seed42 small world is loaded by the dedicated-server code path (as in the starter-melee
harness), every Main.npc slot is deactivated, an arena box is carved with Main.tile[x, y] = new Tile() and solid / platform
tiles are written with SETTILE.  One player (Main.player[1], myPlayer = 1) is spawned non-locally; Player.Update is never
run, the stream writes its position and the few fields the slime reads.  Main.rand is replaced by new UnifiedRandom(seed)
(op SEEDRAND) right before NPC.NewNPC, so the Lean replay starts from the same 56-entry table.

Per frame the stream only calls Main.npc[slot].UpdateNPC(slot) (the method the task names); nothing else of
Main.DoUpdateInWorld runs (no SpawnNPC, no Player.Update -> no contact damage, no projectiles / items)."""
import os, struct, json, shutil, hashlib
from meleelib import *

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "source", "seed42_small.wld")
WORK = os.path.join(HERE, "work")
os.makedirs(WORK, exist_ok=True)
WHO = 1
TARGET.update({"rng": 9})

def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()

# ---- NPC capture -----------------------------------------------------------------------------------------------
NPC_F = [("active", "bool"), ("type", "i32"), ("netID", "i32"), ("aiStyle", "i32"), ("life", "i32"), ("lifeMax", "i32"),
         ("damage", "i32"), ("defense", "i32"), ("width", "i32"), ("height", "i32"), ("scale", "f32"),
         ("knockBackResist", "f32"), ("value", "f32"), ("alpha", "i32"), ("npcSlots", "f32"),
         ("position", "vec2"), ("velocity", "vec2"), ("oldPosition", "vec2"), ("oldVelocity", "vec2"),
         ("direction", "i32"), ("directionY", "i32"), ("oldDirection", "i32"), ("oldDirectionY", "i32"), ("spriteDirection", "i32"),
         ("target", "i32"), ("oldTarget", "i32"), ("aiAction", "i32"), ("collideX", "bool"), ("collideY", "bool"),
         ("wet", "bool"), ("wetCount", "u8"), ("lavaWet", "bool"), ("honeyWet", "bool"), ("shimmerWet", "bool"),
         ("timeLeft", "i32"), ("justHit", "bool"), ("netUpdate", "bool"), ("gfxOffY", "f32"), ("stepSpeed", "f32"),
         ("stairFall", "bool"), ("rotation", "f32"), ("soundDelay", "i32"), ("noGravity", "bool"), ("noTileCollide", "bool"),
         ("lavaImmune", "bool"), ("friendly", "bool"), ("townNPC", "bool"), ("boss", "bool"), ("confused", "bool"),
         ("extraValue", "i32"), ("defDefense", "i32"), ("defDamage", "i32"), ("defLifeMax", "i32"),
         ("whoAmI", "i32"), ("despawnEncouraged", "bool")]
NPC_ARR = [("ai", 0, "f32"), ("ai", 1, "f32"), ("ai", 2, "f32"), ("ai", 3, "f32"),
           ("localAI", 0, "f32"), ("localAI", 1, "f32"), ("localAI", 2, "f32"), ("localAI", 3, "f32"),
           ("immune", 255, "i32"), ("immune", WHO, "i32")]
NPC_SUB = [("frame", "Y", "i32"), ("frame", "Height", "i32"), ("frame", "Width", "i32"), ("netOffset", "X", "f32"), ("netOffset", "Y", "f32"), ("targetRect", "X", "i32"), ("targetRect", "Y", "i32"),
           ("targetRect", "Width", "i32"), ("targetRect", "Height", "i32")]

def npc_reg(s, i): sf2reg(s, "Terraria.Main", "npc"); regidx(s, i)

def npc_capture(s, p, slot):
    for f, k in NPC_F: npc_reg(s, slot); regf(s, f); regval(s, "%s%s" % (p, f), k)
    for f, j, k in NPC_ARR: npc_reg(s, slot); regf(s, f); regidx(s, j); regval(s, "%s%s%d" % (p, f, j), k)
    for a, f, k in NPC_SUB: npc_reg(s, slot); regf(s, a); regf(s, f); regval(s, "%s%s.%s" % (p, a, f), k)
    npc_reg(s, slot); regf(s, "frameCounter"); regstr(s, p + "frameCounter")
    npc_reg(s, slot); regf(s, "color"); regstr(s, p + "color")          # double: ToString("R" round-trip)
    s.gets(p + "NPC.gravity", "Terraria.NPC", "gravity", "f32")
    player_reg(s); regf(s, "nearbyActiveNPCs"); regval(s, p + "player.nearbyActiveNPCs", "f32")

def rng_capture(s, p):
    for k in range(56): s.getf_idx("%srng%d" % (p, k), "rng", "SeedArray", k)
    pass  # inext: derived from draws

def player_reg(s): sf2reg(s, "Terraria.Main", "player"); regidx(s, WHO)
def player_set(s, field, kind, value): player_reg(s); regsetf(s, field, kind, value)

def tile(s, x, y, typ, half=False, slope=0, frameX=0, frameY=0):
    s.tile(dict(x=x, y=y, type=typ, halfBrick=half, slope=slope, frameX=frameX, frameY=frameY))

def setup(s, world, statics):
    """Boot, deactivate every NPC slot, spawn player 1 (non-local Spawn), then the scenario statics."""
    host_base(s, world)
    for i in range(200): npc_reg(s, i); regsetf(s, "active", "bool", False)
    s.new_player(); s.register(WHO); s.setf("player", "active", "bool", True); s.spawn(1)
    s.setf("Main", "myPlayer", "i32", WHO)
    for (target, name, kind, value) in statics:
        if target == "Main": s.setf("Main", name, kind, value)
        else: sets(s, target, name, kind, value)

def decode_val(kind, v):
    if kind == "f32": return "0x%08x" % (v & 0xffffffff)
    if kind == "vec2": return ["0x%08x" % (v[0] & 0xffffffff), "0x%08x" % (v[1] & 0xffffffff)]
    return v
