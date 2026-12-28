#!/usr/bin/env python3
"""Short dry walking / platform-edge sample for the bunny (type 46), vanilla 1.4.5.8 through the private Mono host.

usage: edge_capture.py NAME FRAMES [AI1] [SEED] [SCENARIO]     (SCENARIO: edge (default) or danger_*, see SCENARIOS)

Fixture: the seed-42 small world loaded as in critter_capture.py (dedicated-server load, client_init), every NPC slot
deactivated, player 1 spawned (myPlayer = 1), and an arena carved near the surface: REGION cleared with
Main.tile[x, y] = new Tile(), a stone floor and walls, and on it, from left to right:
  * a 3-tile wood platform (19, frameY 0) 3 tiles above the floor, the bunny on it (NPC.NewNPC bottom),
  * a 1-tile stone step (Collision.StepUp),
  * a 2-tile stone wall (AI_007 jump, velocity.y = -5 then * 1.2),
  * a tall stone wall (AI_007 turn),
  * the player standing on the floor to the right (TargetClosest -> direction 1).
NPC.NewNPC(null, x, y, 46, 0, ai0 = 1, ai1 = AI1, 0, 0, 255) starts the bunny mid-walk so the walk -> idle switch
(ai[1] <= 0: Next(300), Next(100)) and the idle Next(80) rolls come inside a short run. Main.rand is a fresh
UnifiedRandom(SEED) right before NewNPC; per frame only player.nearbyActiveNPCs = 0 and Main.npc[slot].UpdateNPC(slot)
run (the NPC stage of a world with no other NPC), so that stream is the bunny's alone.

Keys are written in critter_capture.py's layout (f{k}.R.u0/b0/k0/near0/u1/b1/near1, f{k}.P.pl.*, st:/get:/arr:, tiles),
with first frame 1, so critter_tolean.py and replay/Bunny.lean read it unchanged."""
import sys
from fullworld import *
from critter_capture import full, key
from slimelib import tile

REGION = (1960, 262, 2040, 300)
FLOOR = 290
STONE, PLATFORM = 1, 19
PLATFORM_ROW, PLATFORM_X = 287, (1990, 1992)
STEP_X, WALL2_X, WALL_X = 1998, 2002, 2006
PLAYER_X = 2025
SPAWN = (1991 * 16 + 8, PLATFORM_ROW * 16)

def floor_tile(tx): return (tx * 16 + 8, FLOOR * 16)

# scenario -> layout. "edge": the walking / platform-edge sample. "danger_*": the AI_007 danger scan with a hostile
# Blue Slime (NewNPC type 1, damage > 0) in slot 1 that is never updated (only the bunny's slot runs), so it is a
# fixed input of every frame: within 200 px in clear sight / behind a wall / just beyond 200 px / next to an idle bunny.
SCENARIOS = {
    "edge": dict(platform=True, steps=True, spawn=SPAWN, ai0=1, threat=None, wall=None),
    "danger_clear": dict(spawn=floor_tile(2000), ai0=1, threat=floor_tile(2008), wall=None),
    "danger_wall": dict(spawn=floor_tile(2000), ai0=1, threat=floor_tile(2008), wall=2004),
    "danger_far": dict(spawn=floor_tile(2000), ai0=1, threat=floor_tile(2015), wall=None),
    "danger_idle": dict(spawn=floor_tile(2000), ai0=0, threat=floor_tile(1996), wall=None),
    # snails (type 359): a closed 3 x 2 room (floor -> wall -> ceiling -> wall: a full rotation cycle), and a drop from
    # 10 tiles up onto the floor followed by a slope tile in its path (Collision_MoveSnailOnSlopes)
    "snail_box": dict(type=359, spawn=(2000 * 16 + 8, FLOOR * 16), ai0=0, threat=None, wall=None,
                      extra=[(1999, y, STONE) for y in range(FLOOR - 3, FLOOR)] + [(2003, y, STONE) for y in range(FLOOR - 3, FLOOR)]
                            + [(x, FLOOR - 3, STONE) for x in range(1999, 2004)]),
    "snail_drop": dict(type=359, spawn=(2010 * 16 + 8, (FLOOR - 10) * 16), ai0=0, threat=None, wall=None,
                       extra=[(2016, FLOOR - 1, STONE, 1)]),
}

def arena(s, sc):
    x0, y0, x1, y1 = REGION
    s.fill(x0, y0, x1, y1)
    t = []
    for x in range(x0 + 6, x1 - 5):
        for y in range(FLOOR, FLOOR + 6): t.append((x, y, STONE))
    for x in list(range(x0, x0 + 6)) + list(range(x1 - 5, x1 + 1)):
        for y in range(y0 + 2, FLOOR): t.append((x, y, STONE))
    if sc.get("platform"):
        for x in range(PLATFORM_X[0], PLATFORM_X[1] + 1): t.append((x, PLATFORM_ROW, PLATFORM))
    if sc.get("steps"):
        t.append((STEP_X, FLOOR - 1, STONE))
        t += [(WALL2_X, FLOOR - 1, STONE), (WALL2_X, FLOOR - 2, STONE)]
        t += [(WALL_X, y, STONE) for y in range(FLOOR - 10, FLOOR)]
    if sc.get("wall") is not None:
        t += [(sc["wall"], y, STONE) for y in range(FLOOR - 10, FLOOR)]
    t += sc.get("extra", [])
    for e in t: tile(s, e[0], e[1], e[2], slope=e[3] if len(e) > 3 else 0)

def build(name, frames, ai1, seed, watch_default=0, scenario="edge"):
    sc = SCENARIOS[scenario]
    s = CStream()
    world = os.path.join(WORK, name + ".wld"); shutil.copyfile(SOURCE, world); os.chmod(world, 0o644)
    base(s, world)
    s.callm2("seed", "sfield", "get_Seed", [], ret="i32", static_type="Terraria.Main", static_field="ActiveWorldFileData")
    for i in range(200): npc_reg(s, i); regsetf(s, "active", "bool", False)
    s.new_player(); s.register(WHO); s.setf("player", "active", "bool", True)
    s.spawn(1); s.setf("Main", "myPlayer", "i32", WHO)
    s.setf("player", "position", "vec2", (PLAYER_X * 16.0, FLOOR * 16 - 42.0))
    s.setf("player", "velocity", "vec2", (0.0, 0.0))
    arena(s, sc)
    needs = json.load(open(os.path.join(HERE, "needs.json")))
    for t, f, k in needs["statics"]:
        if k in ("u16", "i16"): sf2reg(s, t, f); regstr(s, "st:%s:%s" % (t, f))
        else: s.gets("st:%s:%s" % (t, f), t, f, k)
    for t, m, k in needs["getters"]: s.callm2("get:%s:%s" % (t, m), "static", m, [], ret=k, static_type=t)
    for t, f, k in needs["arrays"]: s.dump_arr("arr:%s:%s" % (t, f), t, f, k)
    n2 = json.load(open(os.path.join(HERE, "needs2.json")))
    for t, f, kd in json.load(open(os.path.join(HERE, "il", "static_fields.json"))) + n2["statics"]:
        if kd in ("u8", "u16", "i16", "str", "i64", "u32"): sf2reg(s, t, f); regstr(s, "st:%s:%s" % (t, f))
        elif kd == "vec2": sf2reg(s, t, f); regval(s, "st:%s:%s" % (t, f), "vec2")
        else: s.gets("st:%s:%s" % (t, f), t, f, kd)
    for t, f, kd in n2["arrays"]: s.dump_arr("arr:%s:%s" % (t, f), t, f, kd)
    for t, m, kd in n2["getters"]: s.callm2("get:%s:%s" % (t, m), "static", m, [], ret=kd, static_type=t)
    s.dump2("tiles", *REGION)
    s.seed(seed)
    rng_capture(s, "npcstream0.")
    s.callm2("slot", "static", "NewNPC", [("null", None), ("i32", sc["spawn"][0]), ("i32", sc["spawn"][1]), ("i32", sc.get("type", 46)), ("i32", 0),
             ("f32", float(sc["ai0"])), ("f32", float(ai1)), ("f32", 0.0), ("f32", 0.0), ("i32", 255)], ret="i32", static_type="Terraria.NPC")
    if sc["threat"] is not None:
        s.callm2("threat", "static", "NewNPC", [("null", None), ("i32", sc["threat"][0]), ("i32", sc["threat"][1]), ("i32", 1), ("i32", 0),
                 ("f32", 0.0), ("f32", 0.0), ("f32", 0.0), ("f32", 0.0), ("i32", 255)], ret="i32", static_type="Terraria.NPC")
    rng_capture(s, "afternew.")
    watch = watch_default
    for k in range(1, frames + 1):
        p = "f%d.R." % k
        player_frame(s, "f%d.P" % k)
        for ent in n2.get("player", []):
            f, kd = ent[0], ent[1]
            if kd.startswith("arr:"):
                for j in ent[2]:
                    player_reg(s); regf(s, f); regidx(s, j); regval(s, "f%d.P.pl.%s[%d]" % (k, f, j), kd[4:] if kd[4:] != "int" else "i32")
                continue
            player_reg(s); regf(s, f)
            if kd in ("bool", "i32", "f32", "u8"): regval(s, "f%d.P.pl.%s" % (k, f), kd)
            elif kd == "vec2": regval(s, "f%d.P.pl.%s" % (k, f), "vec2")
            else: regstr(s, "f%d.P.pl.%s" % (k, f))
        for t, f, kd in PER_FRAME_T: s.gets("f%d.T.%s:%s" % (k, t, f), t, f, kd)
        sf2reg(s, "Terraria.Main", "_gameUpdateCount"); regstr(s, "f%d.T.Terraria.Main:_gameUpdateCount" % k)  # CheckDialogue
        player_reg(s); regsetf(s, "nearbyActiveNPCs", "f32", 0.0)
        rng_capture(s, p + "u0."); full(s, p + "b0.", watch); key(s, p + "k0")
        for f, kd in n2.get("others", []):        # the other slots' fields the bunny's update reads (needs2.json)
            for j in range(16):
                if j == watch: continue
                npc_reg(s, j); regf(s, f)
                if kd in ("bool", "i32", "f32", "u8", "vec2"): regval(s, "%sk0.n%d.%s" % (p, j, f), kd)
                else: regstr(s, "%sk0.n%d.%s" % (p, j, f))
        player_reg(s); regf(s, "nearbyActiveNPCs"); regval(s, p + "near0", "f32")
        npc_reg(s, watch); s.callm2("u", "reg", "UpdateNPC", [("i32", watch)])
        rng_capture(s, p + "u1."); full(s, p + "b1.", watch)
        player_reg(s); regf(s, "nearbyActiveNPCs"); regval(s, p + "near1", "f32")
    return s, world

PER_FRAME_T = [("Terraria.Main", "time", "f64"), ("Terraria.Main", "dayTime", "bool"), ("Terraria.Main", "raining", "bool")]

if __name__ == "__main__":
    name, frames = sys.argv[1], int(sys.argv[2])
    ai1 = int(sys.argv[3]) if len(sys.argv) > 3 else 200
    seed = int(sys.argv[4]) if len(sys.argv) > 4 else 20261117
    scenario = sys.argv[5] if len(sys.argv) > 5 else "edge"
    s, world = build(name, frames, ai1, seed, scenario=scenario)
    res, log = run_named(name, s)
    os.remove(world)
    flat = {}
    for t, v in res:
        if isinstance(v, dict) and "ret" in v: v = v["ret"]
        if t.startswith("st:") and isinstance(v, str):
            try: v = int(v)
            except ValueError: pass
        flat[t] = v
    assert flat["slot"] == 0, flat["slot"]
    assert flat.get("threat", 1) == 1, flat.get("threat")
    assert [flat["afternew.rng%d" % i] for i in range(56)] == [flat["npcstream0.rng%d" % i] for i in range(56)], "NewNPC drew"
    tiles = flat.pop("tiles")
    cells = cells2(tiles, *REGION)
    flat["tiles"] = {"%d,%d" % k: [c["type"], int(c["active"]), int(c["half"]), int(c["inActive"]), c["slope"], c["liquid"],
                                   c["liquidType"], c["wall"], c["frameX"], c["frameY"], c["color"]]
                     for k, c in cells.items() if c["active"] or c["wall"] or c["liquid"]}
    for k in range(1, frames + 1):          # no other NPC: the stage stream at the bunny's turn is the stream itself
        for i in range(56):
            flat["f%d.n0.rng%d" % (k, i)] = flat["f%d.R.u0.rng%d" % (k, i)]
            flat["f%d.n1.rng%d" % (k, i)] = flat["f%d.R.u1.rng%d" % (k, i)]
    json.dump(dict(first=1, last=frames, mode="arena", scenario=scenario, watch=0, box=list(REGION), seed_rand=seed, ai1=ai1, flat=flat),
              open(os.path.join(WORK, name + ".json"), "w"))
    b = lambda k, f: flat["f%d.R.b1.%s" % (k, f)]
    for k in range(1, frames + 1):
        if k <= 3 or k % 10 == 0 or b(k, "ai0") != b(k - 1, "ai0") if k > 1 else True:
            pos = [struct.unpack("<f", struct.pack("<I", v & 0xFFFFFFFF))[0] for v in b(k, "position")]
            vel = [struct.unpack("<f", struct.pack("<I", v & 0xFFFFFFFF))[0] for v in b(k, "velocity")]
            print(k, "pos %.2f,%.2f vel %.3f,%.3f" % (*pos, *vel), "ai0/1", struct.unpack("<f", struct.pack("<I", b(k, "ai0")))[0],
                  struct.unpack("<f", struct.pack("<I", b(k, "ai1")))[0], "dir", b(k, "direction"), "gfxOffY", b(k, "gfxOffY"))
