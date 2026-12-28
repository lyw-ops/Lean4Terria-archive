#!/usr/bin/env python3
"""Nearby-container eligibility for crafting and chest auto-close, by direct calls into vanilla 1.4.5.8 on the seed42
copy (dungeon room, see dungeon.py). Each group is a fresh host process. Fixtures: player.position writes (teleport,
no physics), item/field writes through vanilla API, Chest.Unlock, NPC.downedPlantBoss; the piggy bank is a raw tile write (see dungeon.raw_piggy).  -> work/rules.json"""
import json, math, struct
from dungeon import *

def f32(x): return struct.unpack("<f", struct.pack("<f", x))[0]
def vdist(px, py, cx, cy):
    """Vector2.Distance emulated: float32 subtract/multiply/add, double sqrt, float32 result"""
    dx = f32(f32(px) - f32(cx)); dy = f32(f32(py) - f32(cy))
    return f32(math.sqrt(f32(f32(dx * dx) + f32(dy * dy))))

OUT = {}
def run(name, build):
    s = CStream(); setup_native(s, [(0, 3506, 1)], **STAND)
    build(s); res, _ = run_named("rules_" + name, s); return res

# 1. eligibility: locked / unlocked / dresser / behind blocks / in use by an open UI / other player
def g1(s):
    recipe_chests(s, "base")
    s.callm2("locked8", "static", "IsLocked", [("i32", 3203), ("i32", 602)], ret="bool", static_type="Terraria.Chest")
    unlock(s, 8, "unlock8")                               # biome chest: refused while NPC.downedPlantBoss is false
    sets(s, "Terraria.NPC", "downedPlantBoss", "bool", True)   # fixture: post-Plantera flag
    unlock(s, 8, "unlock8_plant")
    s.callm2("locked8_after", "static", "IsLocked", [("i32", 3203), ("i32", 602)], ret="bool", static_type="Terraria.Chest")
    recipe_chests(s, "after_unlock8")
    s.setf("player", "chest", "i32", 21)                 # fixture: as if dresser 21 were open in the UI
    recipe_chests(s, "open21")
    s.setf("player", "chest", "i32", -1)
    s.new_player(); s.register(2); s.setf("player", "active", "bool", True); s.setf("player", "chest", "i32", 24)   # player 2 has dresser 24 open
    s.callm2("back", "static", "get_LocalPlayer", [], ret="player", static_type="Terraria.Main")
    recipe_chests(s, "p2_in_24")
r = dict(run("eligibility", g1))
OUT["eligibility"] = dict(
    note="stand x 3213 floor 604; locked chests 5, 6, 8 are within 600 px; dressers 21 and 24 unlocked (24 behind solid blocks)",
    base=r["base"], chest8_locked_before=r["locked8"]["ret"], unlock8=r["unlock8"]["ret"], unlock8_after_downedPlantBoss=r["unlock8_plant"]["ret"], chest8_locked_after=r["locked8_after"]["ret"],
    after_unlock8=r["after_unlock8"], player_chest_21=r["open21"], player2_has_24_open=r["p2_in_24"])

# 2. void bag, piggy bank tile, open bank: order and de-duplication
def g2(s):
    s.setinv(3, 4131, 1); recipe_chests(s, "voidbag")
    raw_piggy(s, 3223, 603)                      # 2x1 piggy bank on the floor (raw tile fixture)
    recipe_chests(s, "voidbag_piggy")
    s.setf("player", "chest", "i32", 21); recipe_chests(s, "open21_voidbag_piggy")
    s.setf("player", "chest", "i32", -2); recipe_chests(s, "open_piggy")       # bank open via the piggy UI and also in range
    s.setf("player", "chest", "i32", -5); recipe_chests(s, "open_voidvault")   # void vault open: void bag not added again
    s.setf("player", "chest", "i32", -1); s.setinv(4, 5325, 1); recipe_chests(s, "closed_voidbag_too")
r = dict(run("banks", g2))
OUT["banks"] = {k: (r[k] if k in r else None) for k in ("voidbag", "voidbag_piggy", "open21_voidbag_piggy", "open_piggy", "open_voidvault", "closed_voidbag_too")}
OUT["banks"]["note"] = "bank chests have bankChest=true; index printed as stored in Chest.index"

# 3. 600 px boundary for dresser 24 (centre 51184,10176) - float32 Vector2.Distance, '> range' skips
C24 = (3198 * 16 + 16.0, 635 * 16 + 16.0)
pts = [("exact_600_diag", C24[0] - 360, C24[1] - 480), ("diag_plus_1ulp_x", C24[0] - 360 - 1 / 256, C24[1] - 480),
       ("diag_minus_1ulp_x", C24[0] - 360 + 1 / 256, C24[1] - 480), ("exact_600_vertical", C24[0], C24[1] - 600)]
for k in (1, 2, 4, 8, 10, 12, 16, 20, 24, 32, 48, 64):
    pts.append(("vertical_dx_%d_256" % k, C24[0] + k / 256, C24[1] - 600))
pts.append(("vertical_dy_minus_1ulp", C24[0], C24[1] - 600 - 1 / 512))
def g3(s):
    for i, (n, x, y) in enumerate(pts):
        s.setf("player", "position", "vec2", (x, y)); recipe_chests(s, "p%d" % i)
r = dict(run("boundary600", g3))
OUT["boundary600"] = []
for i, (n, x, y) in enumerate(pts):
    inl = any(c["index"] == 24 for c in r["p%d" % i])
    OUT["boundary600"].append(dict(case=n, position=[f32(x), f32(y)], exact_distance=math.hypot(f32(x) - C24[0], f32(y) - C24[1]),
                                   float32_distance=vdist(x, y, *C24), dresser24_included=inl, predicted=vdist(x, y, *C24) <= 600.0))

# 4. bank square range: piggy bank at (3223..3224,603); bank region = player Center tile +- (int)(600/16 + 2) = 39 tiles
PIG = 3223
def g4(s):
    raw_piggy(s, PIG, 603)
    s.dump2("pig", PIG - 1, 602, PIG + 2, 603)
    for i, dx in enumerate(range(-42, -36)):
        cx = (PIG + dx) * 16 + 8.0            # player Center x at the middle of tile 3209+dx
        s.setf("player", "position", "vec2", (cx - 10, POS[1])); recipe_chests(s, "bx%d" % i)
    for i, dx in enumerate(range(36, 43)):
        cx = (PIG + dx) * 16 + 8.0
        s.setf("player", "position", "vec2", (cx - 10, POS[1])); recipe_chests(s, "bX%d" % i)
r = dict(run("bankrange", g4))
pig = cells2(r["pig"], PIG - 1, 602, PIG + 2, 603)
OUT["bank_range"] = dict(piggy_cells={"%d,%d" % k: "%d@%d,%d" % (c["type"], c["frameX"], c["frameY"]) for k, c in pig.items() if c["active"]}, radius_tiles=39,
    left=[dict(center_tile_x=PIG + dx, bank_in=any(c["bankChest"] for c in r["bx%d" % i])) for i, dx in enumerate(range(-42, -36))],
    right=[dict(center_tile_x=PIG + dx, bank_in=any(c["bankChest"] for c in r["bX%d" % i])) for i, dx in enumerate(range(36, 43))])

# 5. auto-close (Player.HandleBeingInChestRange) sweep: dresser 21 (3218,602) 3x2 and chest 8 (3203,602) 2x2
def g5(s):
    i = 0
    for cid, (cx, cy) in ((21, (3218, 602)), (8, (3203, 602))):
        for x in range(cx * 16 - 160, cx * 16 + 220, 2):
            s.setf("player", "position", "vec2", (float(x), POS[1])); s.setf("player", "chest", "i32", cid)
            s.setf("player", "chestX", "i32", cx); s.setf("player", "chestY", "i32", cy)
            s.callm2("_h", "player", "HandleBeingInChestRange", []); s.getf("c%d_x%d" % (cid, x), "player", "chest", "i32")
        for y in range(cy * 16 - 140, cy * 16 + 120, 2):
            s.setf("player", "position", "vec2", (cx * 16.0, float(y))); s.setf("player", "chest", "i32", cid)
            s.setf("player", "chestX", "i32", cx); s.setf("player", "chestY", "i32", cy)
            s.callm2("_h", "player", "HandleBeingInChestRange", []); s.getf("c%d_y%d" % (cid, y), "player", "chest", "i32")
r = dict(run("autoclose", g5))
OUT["autoclose"] = {}
for cid, (cx, cy) in ((21, (3218, 602)), (8, (3203, 602))):
    xs = [(x, r["c%d_x%d" % (cid, x)] == cid) for x in range(cx * 16 - 160, cx * 16 + 220, 2)]
    ys = [(y, r["c%d_y%d" % (cid, y)] == cid) for y in range(cy * 16 - 140, cy * 16 + 120, 2)]
    kept_x = [x for x, k in xs if k]; kept_y = [y for y, k in ys if k]
    OUT["autoclose"][str(cid)] = dict(chestXY=[cx, cy], y_fixed=POS[1], x_fixed=cx * 16.0, kept_open_position_x=[min(kept_x), max(kept_x)],
                                     kept_open_position_y=[min(kept_y), max(kept_y)], samples_x=xs, samples_y=ys)
json.dump(OUT, open("work/rules.json", "w"), indent=1)
print(json.dumps({k: v for k, v in OUT.items() if k not in ("boundary600", "autoclose")}, indent=None)[:3000])
for b in OUT["boundary600"]: print(b["case"], b["position"], "%.7f %.7f" % (b["exact_distance"], b["float32_distance"]), b["dresser24_included"], "pred", b["predicted"])
for k, v in OUT["autoclose"].items(): print("autoclose", k, v["kept_open_position_x"], v["kept_open_position_y"])
