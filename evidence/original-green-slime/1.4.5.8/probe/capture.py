#!/usr/bin/env python3
"""Capture vanilla 1.4.5.8 NPC.UpdateNPC frames of one Green Slime (netID -3) per scenario.

usage: capture.py [scenario ...]        (default: every scenario of scenarios.py)
Each scenario writes ../cases/<name>.txt (Lean replay input + expected values) and work/<name>.json (raw capture).

Frame k (k = 1..n), in this order inside the host:
  1. the scenario's player inputs for frame k are written into Main.player[1] (position, dead, ghost, aggro,
     itemAnimation) and optional events into the slime (life / justHit: the "hit" used for wake-up tests);
  2. Main.npc[slot].UpdateNPC(slot);
  3. the slime fields, NPC.gravity, Main.player[1].nearbyActiveNPCs and Main.rand.SeedArray are read.
Frame 0 is the state right after NPC.NewNPC(null, x, y, -3, 0, 0, 0, 0, 0, 255)."""
import sys, json, shutil, struct
from slimelib import *
import scenarios as SC

CASES = os.path.join(os.path.dirname(HERE), "cases")
os.makedirs(CASES, exist_ok=True)
STATIC_READS = [("Terraria.Main", "dayTime", "bool"), ("Terraria.Main", "slimeRain", "bool"), ("Terraria.Main", "worldSurface", "f64"),
                ("Terraria.Main", "rockLayer", "f64"), ("Terraria.Main", "maxTilesX", "i32"), ("Terraria.Main", "maxTilesY", "i32"),
                ("Terraria.Main", "netMode", "i32"), ("Terraria.Main", "dedServ", "bool"), ("Terraria.Main", "remixWorld", "bool"),
                ("Terraria.Main", "getGoodWorld", "bool"), ("Terraria.Main", "noTrapsWorld", "bool"), ("Terraria.Main", "hardMode", "bool"),
                ("Terraria.NPC", "activeRangeX", "i32"), ("Terraria.NPC", "activeRangeY", "i32"), ("Terraria.NPC", "activeTime", "i32")]
SET_READS = [("SlimeCanContainItems", "bool"), ("TakesDamageFromHostilesWithoutBeingFriendly", "bool"), ("ConveyorBeltCollision", "bool")]
PF = [("active", "bool"), ("dead", "bool"), ("ghost", "bool"), ("aggro", "i32"), ("itemAnimation", "i32"), ("width", "i32"),
      ("height", "i32"), ("tankPet", "i32")]

def f32bits(x): return struct.unpack("<I", struct.pack("<f", x))[0]
def f64bits(x): return struct.unpack("<Q", struct.pack("<d", x))[0]

def build(sc):
    s = CStream()
    world = os.path.join(WORK, sc["name"] + ".wld"); shutil.copyfile(SOURCE, world)
    statics = [("Main", "dayTime", "bool", sc.get("day", True))]
    if "worldSurface" in sc: statics.append(("Main", "worldSurface", "f64", sc["worldSurface"]))
    if "rockLayer" in sc: statics.append(("Main", "rockLayer", "f64", sc["rockLayer"]))
    setup(s, world, statics)
    x0, y0, x1, y1 = SC.REGION
    s.fill(x0, y0, x1, y1)
    for t in SC.arena_tiles(sc): tile(s, *t)
    s.dump2("tiles", x0, y0, x1, y1)
    for t, f, k in STATIC_READS: s.gets("st." + f, t, f, k)
    s.callm2("st.sWidth", "static", "get_sWidth", [], ret="i32", static_type="Terraria.NPC")
    s.callm2("st.sHeight", "static", "get_sHeight", [], ret="i32", static_type="Terraria.NPC")
    s.callm2("st.GameMode", "static", "get_GameMode", [], ret="i32", static_type="Terraria.Main")
    for f, k in SET_READS: s.dump_arr("set." + f, "Terraria.ID.NPCID+Sets", f, k)
    s.dump_arr("st.npcFrameCount", "Terraria.Main", "npcFrameCount", "int")
    for i in range(255):
        sf2reg(s, "Terraria.Main", "player"); regidx(s, i); regf(s, "active"); regval(s, "pact%d" % i, "bool")
    s.seed(sc["seed"])
    rng_capture(s, "seed.")
    sx, sy = sc["spawn"]
    s.callm2("slot", "static", "NewNPC", [("null", None), ("i32", sx), ("i32", sy), ("i32", -3), ("i32", 0), ("f32", 0.0),
             ("f32", 0.0), ("f32", 0.0), ("f32", 0.0), ("i32", 255)], ret="i32", static_type="Terraria.NPC")
    npc_capture(s, "f0.", 0); rng_capture(s, "f0.")
    plan = []
    for k in range(1, sc["frames"] + 1):
        inp = SC.player_input(sc, k)
        s.setf("player", "position", "vec2", (inp["x"], inp["y"]))
        for f in ("dead", "ghost"): s.setf("player", f, "bool", inp[f])
        for f in ("aggro", "itemAnimation"): s.setf("player", f, "i32", inp[f])
        ev = SC.events(sc, k)
        for f, kind, v in ev:
            npc_reg(s, 0)
            if kind == "vec2": s.b += bytes([78]) + bstr(f) + bytes([3]) + struct.pack("<ff", *v)
            else: regsetf(s, f, kind, v)
        npc_reg(s, 0); s.callm2("upd%d" % k, "reg", "UpdateNPC", [("i32", 0)])
        npc_capture(s, "f%d." % k, 0); rng_capture(s, "f%d." % k)
        for f, kd in PF: player_reg(s); regf(s, f); regval(s, "f%d.pl.%s" % (k, f), kd)
        player_reg(s); regf(s, "npcTypeNoAggro"); regidx(s, 1); regval(s, "f%d.pl.noAggro" % k, "bool")
        plan.append(dict(k=k, player=inp, events=ev))
    return s, world, plan

def run(sc):
    s, world, plan = build(sc)
    before = sha(SOURCE)
    res, _ = run_named(sc["name"], s)
    assert sha(SOURCE) == before
    os.remove(world)
    flat = {}
    for t, v in res:
        if isinstance(v, dict) and "ret" in v: v = v["ret"]
        flat[t] = v
    return flat, plan

def tiles_list(flat):
    x0, y0, x1, y1 = SC.REGION
    cells = cells2(flat["tiles"], x0, y0, x1, y1)
    out = []
    for (x, y), c in sorted(cells.items()):
        if not c["active"]:
            assert c["liquid"] == 0, (x, y)
            continue
        shape = 1 if c["half"] else (1 + c["slope"] if c["slope"] else 0)
        out.append((x, y, c["type"], shape, int(c["inActive"]), c["frameX"], c["frameY"], c["color"]))
    return out

FIELDS = ([f for f, _ in NPC_F] + ["%s%d" % (f, j) for f, j, _ in NPC_ARR] + ["%s.%s" % (a, f) for a, f, _ in NPC_SUB]
          + ["frameCounter", "color", "NPC.gravity", "player.nearbyActiveNPCs"])
KINDS = dict([(f, k) for f, k in NPC_F] + [("%s%d" % (f, j), k) for f, j, k in NPC_ARR] + [("%s.%s" % (a, f), k) for a, f, k in NPC_SUB]
             + [("NPC.gravity", "f32"), ("player.nearbyActiveNPCs", "f32"), ("frameCounter", "str"), ("color", "str")])

def fmt(kind, v):
    if kind == "f32": return "%d" % (v if isinstance(v, int) else f32bits(v))
    if kind == "vec2": return "%d %d" % ((v[0], v[1]) if isinstance(v[0], int) else (f32bits(v[0]), f32bits(v[1])))
    if kind == "bool": return "1" if v else "0"
    if kind == "str":
        if v.startswith("{R:"):
            return ",".join(p.split(":")[1] for p in v.strip("{}").split())
        return repr(float(v))
    return "%d" % v

def frame_values(flat, p):
    vals = []
    for f in FIELDS:
        v = flat[p + f]
        vals.append("%s=%s" % (f, fmt(KINDS[f], v).replace(" ", ",")))
    vals.append("rng=" + ",".join(str(flat["%srng%d" % (p, i)]) for i in range(1, 56)))
    return vals

def write_case(sc, flat, plan):
    st = {k[3:]: v for k, v in flat.items() if k.startswith("st.")}
    sets = {k[4:]: (1 in v) for k, v in flat.items() if k.startswith("set.")}
    active_players = [i for i in range(255) if flat["pact%d" % i]]
    assert active_players == [WHO], active_players
    assert st["netMode"] == 0 and st["dedServ"] and not st["remixWorld"] and not st["getGoodWorld"] and not st["noTrapsWorld"]
    assert st["GameMode"] == 0 and not st["hardMode"]
    assert sets["SlimeCanContainItems"] and not sets["TakesDamageFromHostilesWithoutBeingFriendly"], sets
    path = os.path.join(CASES, sc["name"] + ".txt")
    with open(path, "w") as o:
        o.write("# Green Slime capture: vanilla Terraria 1.4.5.8 TerrariaServer.exe, private Mono host, seed42 copy\n")
        o.write("# scenario %s: %s\n" % (sc["name"], sc["doc"]))
        o.write("case %s\n" % sc["name"])
        o.write("seed %d\n" % sc["seed"])
        o.write("world %d %d %d %d %d %d %d %d %d %d %d %d %d\n" % (
            st["dayTime"], st["slimeRain"], f64bits(st["worldSurface"]), f64bits(st["rockLayer"]), st["maxTilesX"], st["maxTilesY"],
            st["activeRangeX"], st["activeRangeY"], st["activeTime"], st["sWidth"], st["sHeight"], 1, st["npcFrameCount"][1]))
        o.write("sets conveyorBeltCollision=%d\n" % sets["ConveyorBeltCollision"])
        o.write("seedtable " + ",".join(str(flat["seed.rng%d" % i]) for i in range(1, 56)) + "\n")
        for t in tiles_list(flat): o.write("tile %d %d %d %d %d %d %d %d\n" % t)
        o.write("spawn %d %d\n" % tuple(sc["spawn"]))
        o.write("expect 0 " + " ".join(frame_values(flat, "f0.")) + "\n")
        for fr in plan:
            k, pl = fr["k"], fr["player"]
            pf = {f: flat["f%d.pl.%s" % (k, f)] for f, _ in PF}
            o.write("player %d %d %d %d %d %d %d %d %d %d %d %d\n" % (k, WHO, pf["active"], pl["dead"], pl["ghost"], f32bits(pl["x"]), f32bits(pl["y"]),
                    pf["width"], pf["height"], pl["aggro"], pl["itemAnimation"], flat["f%d.pl.noAggro" % k]))
            assert pf["tankPet"] == -1 and pf["dead"] == pl["dead"] and pf["aggro"] == pl["aggro"]
            for f, kind, v in fr["events"]: o.write("event %d %s %s\n" % (k, f, fmt(kind, v)))
            o.write("expect %d " % k + " ".join(frame_values(flat, "f%d." % k)) + "\n")
    return path

def main(names):
    todo = [sc for sc in SC.all_scenarios() if not names or sc["name"] in names]
    for sc in todo:
        flat, plan = run(sc)
        meta = {k: v for k, v in sc.items() if k != "player"}
        json.dump(dict(scenario=meta, plan=plan), open(os.path.join(WORK, sc["name"] + ".json"), "w"))
        p = write_case(sc, flat, plan)
        alive = sum(1 for k in range(sc["frames"] + 1) if flat["f%d.active" % k])
        print("%-28s frames=%4d active=%4d -> %s" % (sc["name"], sc["frames"], alive, os.path.relpath(p, HERE)))

if __name__ == "__main__":
    main(sys.argv[1:])
