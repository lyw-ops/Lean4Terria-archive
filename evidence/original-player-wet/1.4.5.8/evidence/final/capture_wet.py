#!/usr/bin/env python3
"""Ordinary-water player traces, vanilla 1.4.5.8 Classic, local player 1 (native key input through PlayerInput),
full seed42 copy (probe/source, read-only) + private pool fixtures, independent HOME (probe/home).
Per frame, the Session runs: Main.SwapRandom("UpdatePlayers") -> keys -> Player.Update(1) -> snapshot here ->
UpdateItems -> draw-side bookkeeping. No Liquid.UpdateLiquid runs, so the fixture water stays where it is written.
Fixtures before frame 1: SETTILE (whole tile replaced: air or stone, wall 0, liquid 0), then SETLIQUID (op 84:
tile.liquid = amount, liquidType). Both lists are stored in the trace ("tiles", "liquids") for the Lean replay.
usage: capture_wet.py [scenario ...]  -> ../traces/<scenario>.json"""
import sys, os, json, struct
from flowlib import *
TR = os.path.join(HERE, "..", "traces"); os.makedirs(TR, exist_ok=True)
PL = [("position", "vec2"), ("velocity", "vec2"), ("wet", "bool"), ("wetCount", "u8"), ("lavaWet", "bool"), ("honeyWet", "bool"),
      ("shimmerWet", "bool"), ("jump", "i32"), ("fallStart", "i32"), ("gravity", "f32"), ("maxFallSpeed", "f32"),
      ("releaseJump", "bool"), ("controlJump", "bool"), ("gfxOffY", "f32"), ("stepSpeed", "f32"), ("direction", "i32"),
      ("slideDir", "i32"), ("sliding", "bool"), ("justJumped", "bool"), ("statLife", "i32")]
STATICS = [("Terraria.Player", "jumpHeight", "i32"), ("Terraria.Player", "jumpSpeed", "f32")]

def bits(x): return "%08x" % struct.unpack("<I", struct.pack("<f", x))[0]
def air(x, y): return dict(x=x, y=y, type=0, active=False)
def stone(x, y): return dict(x=x, y=y, type=1, frameX=0, frameY=0)
def setliquid(s, x, y, amount, kind=0): s.b += bytes([84]) + struct.pack("<iiBB", x, y, amount, kind)

def pool(level_top=255, top_row=296, bottom_row=300, kind=0):
    """stone basin: walls x 2056 and 2065 (rows 295..301 -> rows 296..301 stone, 295 air), floor row 301,
    interior x 2057..2064 rows 295..300 air; water rows top_row..bottom_row (255), top_row with level_top"""
    tiles, liquids = [], []
    for x in range(2056, 2066):
        tiles.append(air(x, 295))
        for y in range(296, 302):
            tiles.append(stone(x, y) if x in (2056, 2065) or y == 301 else air(x, y))
    for x in range(2057, 2065):
        for y in range(top_row, bottom_row + 1):
            liquids.append((x, y, level_top if y == top_row else 255, kind))
    return tiles, liquids

def puddle(level, x0=2050, x1=2066, kind=0):
    """water standing on the flat floor: row 295 (above floor row 296) filled with `level`, no walls"""
    tiles = [air(x, 295) for x in range(x0, x1)]
    return tiles, [(x, 295, level, kind) for x in range(x0, x1)]

def run(name, fixture, script, stand=2055, floor=296, doc=""):
    tiles, liquids = fixture
    def pre(s):
        for t in tiles: s.tile(t)
        for x, y, a, k in liquids: setliquid(s, x, y, a, k)
    f = Session([], stand, floor, (2050, 286, 2068, 302), "wet_" + name, chests=True, pre=pre)
    def snap(s, p):
        for n, k in PL: s.getf(p + "pl." + n, "player", n, k)
        for t, n, k in STATICS: s.gets(p + "st." + n, t, n, k)
        s.gets(p + "col.up", "Terraria.Collision", "up", "bool"); s.gets(p + "col.down", "Terraria.Collision", "down", "bool")
    for phase, keys, n in script:
        for _ in range(n): f.tick(phase, keys, None, extra=snap)
    box0, ticks = f.run()
    frames = []
    for k, t in enumerate(ticks):
        x = t["extra"]
        pl = {n: (list(x["pl." + n]) if isinstance(x["pl." + n], tuple) else x["pl." + n]) for n, _ in PL}
        for n in ("position", "velocity"): pl[n + "_bits"] = [bits(v) for v in pl[n]]
        for n in ("gravity", "maxFallSpeed", "gfxOffY", "stepSpeed"): pl[n + "_bits"] = bits(pl[n])
        frames.append(dict(t=k + 1, phase=t["phase"], keys=t["keys"], player=pl,
                           jumpHeight=x["st.jumpHeight"], jumpSpeed=x["st.jumpSpeed"], jumpSpeed_bits=bits(x["st.jumpSpeed"]),
                           collisionUp=x["col.up"], collisionDown=x["col.down"], rng_draws_players_stage=t["rng_draws_players_stage"]))
    out = dict(format="lean4terria-player-wet-trace-v1", scenario=name, doc=doc, stand=[stand, floor],
               tiles=tiles, liquids=liquids, frames=frames)
    json.dump(out, open(os.path.join(TR, name + ".json"), "w"))
    return out

def show(o, every=5):
    print("==", o["scenario"], len(o["frames"]), "frames")
    prev = None
    for f in o["frames"]:
        p = f["player"]; key = (p["wet"], p["wetCount"] > 0, f["phase"])
        if key != prev or f["t"] % every == 0:
            print("  t%-3d %-10s pos=%s vel=%s wet=%d wc=%d jump=%d g=%.3f mf=%.2f jh=%d js=%.2f up=%d dn=%d rng=%d" % (
                f["t"], f["phase"], [round(v, 3) for v in p["position"]], [round(v, 3) for v in p["velocity"]], p["wet"], p["wetCount"],
                p["jump"], p["gravity"], p["maxFallSpeed"], f["jumpHeight"], f["jumpSpeed"], f["collisionUp"], f["collisionDown"], f["rng_draws_players_stage"]))
        prev = key

R, L, J = {"Right"}, {"Left"}, {"Jump"}
SC = {
 "w_walk_in": dict(fix=pool(), doc="full pool (rows 296-300 at 255); walk right in, sink, hit the far wall, idle, jumps from the bottom, walk left and jump out over the near wall",
    script=[("idle", (), 5), ("right", R, 70), ("idle", (), 30), ("jump", J, 20), ("idle", (), 30), ("leftjump", {"Left", "Jump"}, 30), ("left", L, 30), ("idle", (), 30)]),
 "w_fall_in": dict(fix=pool(), stand=2060, floor=280, doc="player starts 16 tiles above the full pool (feet at row 280), falls in at speed, sinks to the floor",
    script=[("fall", (), 90), ("right", R, 15), ("idle", (), 15)]),
 "w_bottom_jumps": dict(fix=pool(), stand=2060, floor=301, doc="player starts standing on the pool floor, already submerged; tap jump, hold jump, re-press, walk both ways",
    script=[("idle", (), 10), ("tap", J, 1), ("idle", (), 45), ("hold", J, 45), ("idle", (), 10), ("tap2", J, 3), ("idle", (), 40), ("right", R, 25), ("left", L, 25)]),
 "w_surface_100": dict(fix=pool(level_top=100), doc="pool with the top row at liquid 100 (surface 9.75 px lower); walk in, jump at the surface, walk out",
    script=[("idle", (), 5), ("right", R, 60), ("idle", (), 20), ("jump", J, 25), ("idle", (), 20), ("leftjump", {"Left", "Jump"}, 40), ("left", L, 20)]),
 "w_shallow_161": dict(fix=puddle(161), doc="ankle-deep water (row 295 at 161): the WetCollision box (bottom pos.y + 32) just reaches the surface; walk right, jump, walk left",
    script=[("idle", (), 5), ("right", R, 40), ("jump", J, 15), ("idle", (), 25), ("left", L, 40)]),
 "w_shallow_160": dict(fix=puddle(160), doc="row 295 at 160: surface exactly at the box bottom, not wet; same input as w_shallow_161",
    script=[("idle", (), 5), ("right", R, 40), ("jump", J, 15), ("idle", (), 25), ("left", L, 40)]),
 "w_shallow_exit": dict(fix=puddle(255, 2050, 2058), doc="puddle (255) only up to x 2057; walk right out of it onto dry floor, back in, jump inside",
    script=[("idle", (), 5), ("right", R, 50), ("left", L, 50), ("jump", J, 20), ("idle", (), 30)]),
 "h_walk_in": dict(fix=pool(kind=2), doc="honey pool (kind 2), same input as w_walk_in",
    script=[("idle", (), 5), ("right", R, 70), ("idle", (), 30), ("jump", J, 20), ("idle", (), 30), ("leftjump", {"Left", "Jump"}, 30), ("left", L, 30), ("idle", (), 30)]),
 "h_fall_in": dict(fix=pool(kind=2), stand=2060, floor=280, doc="fall 16 tiles into a honey pool",
    script=[("fall", (), 120), ("right", R, 15), ("idle", (), 15)]),
 "h_bottom_jumps": dict(fix=pool(kind=2), stand=2060, floor=301, doc="start on the honey pool floor; jumps and walking",
    script=[("idle", (), 10), ("tap", J, 1), ("idle", (), 45), ("hold", J, 45), ("idle", (), 10), ("right", R, 25), ("left", L, 25)]),
 "h_shallow_161": dict(fix=puddle(161, kind=2), doc="honey puddle at 161: walk right, jump, walk left",
    script=[("idle", (), 5), ("right", R, 40), ("jump", J, 15), ("idle", (), 25), ("left", L, 40)]),
}
if __name__ == "__main__":
    for name, sc in SC.items():
        if len(sys.argv) > 1 and name not in sys.argv[1:]: continue
        o = run(name, sc["fix"], sc["script"], stand=sc.get("stand", 2055), floor=sc.get("floor", 296), doc=sc["doc"])
        show(o, every=10)
