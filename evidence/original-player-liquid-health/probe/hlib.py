"""Vanilla 1.4.5.8 breath / drowning / lava health captures: the real local-player Player.Update(1) on a private seed42
copy, frame by frame, with the frame schedule of the bucket probe (UpdatePlayers stream, keys, Update(1),
UpdateItems + UpdateWorld_Items, mouseInterface reset, Liquid statics, UpdateLiquid every second frame).

Per frame, after Player.Update: the PF fields below, buffType / buffTime / hurtCooldowns (reflective dump), the
players-stream draw count, the liquid-stream draw count, changed world cells.
"""
import os, sys, json, time, struct
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "tools"))
import blib, rec
from blib import HOST, OSX, load_replica, WHO, parse_arena
from rlib import RStream
from droplib import client_init
from hostio import run_host

PF = [("position", "vec2"), ("velocity", "vec2"), ("wet", "bool"), ("lavaWet", "bool"), ("honeyWet", "bool"),
      ("wetCount", "u8"), ("breath", "i32"), ("breathCD", "i32"), ("breathMax", "i32"), ("statLife", "i32"),
      ("statLifeMax", "i32"), ("statLifeMax2", "i32"), ("lifeRegen", "i32"), ("lifeRegenTime", "f32"),
      ("lifeRegenCount", "i32"), ("immune", "bool"), ("immuneTime", "i32"), ("immuneNoBlink", "bool"),
      ("lavaTime", "i32"), ("lavaMax", "i32"), ("lavaImmune", "bool"), ("dead", "bool"), ("respawnTimer", "i32"),
      ("onFire", "bool"), ("merman", "bool"), ("direction", "i32"), ("itemAnimation", "i32"), ("statDefense", "i32"),
      ("controlLeft", "bool"), ("controlRight", "bool"), ("controlJump", "bool")]


def run(sc):
    """sc: name, stand, floor, arena (blib format) or None, settle, frames [(n, keys)], set [(field, kind, value)]"""
    s = RStream(); load_replica(s); client_init(s); s.callstatic("Terraria.Map.MapHelper", "Initialize")
    s.combat_font_stub()
    s.new_player(); s.register(WHO); s.setf("player", "active", "bool", True); s.spawn(1); s.setf("Main", "myPlayer", "i32", WHO)
    ar = parse_arena(sc)
    if ar:
        s.fill(*ar["box"])
        for (x, y), (t, sl, half) in sorted(ar["tiles"].items()):
            s.tile(dict(x=x, y=y, type=t, active=True, halfBrick=half, slope=sl))
        for (x, y), (amt, lt) in sorted(ar["liquids"].items()): s.setliq(x, y, amt, lt)
    px, py = sc["stand"] * 16.0, sc["floor"] * 16.0 - 42.0
    s.setf("player", "position", "vec2", (px, py)); s.setf("player", "velocity", "vec2", (0.0, 0.0))
    s.setf("player", "fallStart", "i32", int(py / 16)); s.setf("player", "oldPosition", "vec2", (px, py))
    for f, k, v in sc.get("set", []): s.setf("player", f, k, v)
    if sc.get("client", False): s.setf("Main", "dedServ", "bool", False)   # a client run needs a graphics device (CaptureManager); unused
    s.getf("Main.dedServ", "Main", "dedServ", "bool")
    s.callm2s("swap", "Terraria.Main", "SwapRandom", [("str", "UpdatePlayers")]); s.seedarr("players0")
    s.callm2s("swap", "Terraria.Main", "SwapRandom", [("str", "UpdateItems")])
    s.defsnap([("player", a, k) for a, k in PF])
    s.snap("t0.p")                                           # the state the first frame starts from
    for arr in ("buffType", "buffTime", "hurtCooldowns"):
        s.player_reg(); s.regf(arr); s.dumpreg("t0.%s" % arr)
    plan, skip, t = [], 0, 0
    for n, keys in [(sc.get("settle", 0), ())] + sc["frames"]:
        for _ in range(n):
            t += 1
            s.callm2s("swap", "Terraria.Main", "SwapRandom", [("str", "UpdatePlayers")])
            s.keys(set(keys)); s.setf("Main", "screenPosition", "vec2", (0.0, 0.0))
            s.calli("Update", WHO)
            s.snap("t%d.p" % t)
            for arr in ("buffType", "buffTime", "hurtCooldowns"):
                s.player_reg(); s.regf(arr); s.dumpreg("t%d.%s" % (t, arr))
            s.seedarr("t%d.players" % t)
            s.callm2s("swap", "Terraria.Main", "SwapRandom", [("str", "UpdateItems")])
            s.callm("ui", "maininst", "UpdateWorld_Items", [])
            s.setf("player", "mouseInterface", "bool", False)
            s.sets("Terraria.Liquid", "cycles", "i32", 7); s.sets("Terraria.Liquid", "curMaxLiquid", "i32", 25000)
            skip += 1; ran = skip > 1
            if ran:
                skip = 0
                s.callm2s("swap", "Terraria.Main", "SwapRandom", [("str", "UpdateLiquid")])
                s.callm2s("ul", "Terraria.Liquid", "UpdateLiquid", [])
            plan.append(dict(t=t, keys=sorted(keys), liquid=ran))
    t0 = time.time()
    data, log, ok = run_host(HOST, OSX, os.path.join(HERE, "work"), sc["name"], s.end(), check=False)
    for ext in (".cmd.bin", ".res.bin"):
        try: os.remove(os.path.join(HERE, "work", sc["name"] + ext))
        except OSError: pass
    if not ok:
        raise SystemExit("host failed: %s\n%s" % (sc["name"], "\n".join(l for l in log.splitlines() if "xception" in l or l.strip().startswith("at "))[:4000]))
    by = dict(s.decode(data))
    seed = lambda p: [by["%s.s%d" % (p, i)] for i in range(56)]
    out = dict(name=sc["name"], note=sc.get("note", ""), stand=sc["stand"], floor=sc["floor"], set=sc.get("set", []),
               arena=ar and dict(box=ar["box"], tiles=[[x, y, t, sl, h] for (x, y), (t, sl, h) in sorted(ar["tiles"].items())],
                                 liquids=[[x, y, a, l] for (x, y), (a, l) in sorted(ar["liquids"].items())]),
               players0=seed("players0"), frames=[],
               start=dict(player=by["t0.p"], buffType=by["t0.buffType"], buffTime=by["t0.buffTime"], hurtCooldowns=by["t0.hurtCooldowns"]))
    pl, il = seed("players0"), 0
    for fr in plan:
        t = fr["t"]
        cur = seed("t%d.players" % t); n, il0 = rec.draws(il, pl, cur)
        f = dict(fr, player=by["t%d.p" % t], buffType=by["t%d.buffType" % t], buffTime=by["t%d.buffTime" % t],
                 hurtCooldowns=by["t%d.hurtCooldowns" % t], player_draws=n, players_inext=il, players_seed=pl)
        il = il0; pl = cur
        out["frames"].append(f)
    out["host_seconds"] = round(time.time() - t0, 1)
    return out
