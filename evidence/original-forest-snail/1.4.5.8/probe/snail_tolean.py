#!/usr/bin/env python3
"""Critter capture (replica mode, checked against the original NPC stage by critter_compare.py) -> line-oriented case file
for replay/Bunny.lean.

usage: critter_tolean.py work/NAME.json OUT.txt

Lines (floats as IEEE bit patterns: f32 as uint32, f64 as uint64):
  world maxTilesX maxTilesY worldSurface(f64) bottomWorld(f32) activeRangeX activeRangeY activeTime sWidth sHeight
        frameHeight frameCount dayTime eclipse slimeRain storming expert master netMode
  set NAME N i1 i2 ...            (bool sets as the true indices: tileSolid tileSolidTop platforms tileDungeon
                                   ignoredByNpcStepUp)
  tile x y type active half inActive slope liquid liquidType wall frameX frameY
  box x0 y0 x1 y1                 (tiles outside the captured box are not used by these frames)
  spawn SLOT X Y AI0 AI1 AI2 AI3 TARGET   (the NPC.NewNPC call: bottom, ai arguments as f32 bits)
  init FIELD VALUE ...            (the watched NPC right before its first UpdateNPC: NPC.NewNPC's result)
  frame K
  player whoAmI active dead ghost px py width height aggro itemAnimation noAggro talkNPC stinky tankPet
  other slot type friendly damage stinky px py width height noTileCollide   (active NPCs other than the watched one, as
                                   they stand at its turn; type from netID; captures made before damage / size /
                                   noTileCollide were recorded hold friendly town NPCs only and write 0 for those)
  rng0 INEXT t0 .. t55            ("UpdateNPCs" stream at the watched slot's turn; INEXT chained from frame 1)
  rng1 t0 .. t55                  (the table right after its UpdateNPC)
  near0 F32  near1 F32            (player.nearbyActiveNPCs before / after its UpdateNPC)
  expect FIELD VALUE ...          (the NPC fields right after its UpdateNPC)
Every NPC field the capture shows changing inside any frame must be one of FIELDS (checked here)."""
import sys, os, json, struct
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "tools"))
from placelib import draws_between

NETIDMAP = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "il", "NPCID.NetIdMap.json")))
def ntype(nid): return NETIDMAP[-nid - 1] if nid < 0 else nid

FIELDS = ["active", "position", "velocity", "oldPosition", "oldVelocity", "direction", "directionY", "oldDirection",
          "oldDirectionY", "spriteDirection", "target", "oldTarget", "targetRect.X", "targetRect.Y", "targetRect.Width",
          "targetRect.Height", "ai0", "ai1", "ai2", "ai3", "localAI0", "localAI1", "localAI2", "localAI3", "collideX",
          "collideY", "wet", "wetCount", "lavaWet", "honeyWet", "shimmerWet", "friendly", "catchableNPCTempImmunityCounter",
          "netUpdate", "justHit", "gfxOffY", "stepSpeed", "stairFall", "frame.Y", "frameCounter", "timeLeft",
          "dontTakeDamage", "soundDelay", "life", "lifeMax", "width", "height", "type", "aiStyle", "npcSlots", "noGravity",
          "noTileCollide", "rotation", "scale", "knockBackResist", "catchItem", "releaseOwner", "SpawnedFromStatue",
          "extraValue", "damage", "despawnEncouraged"]
F64 = {"frameCounter"}

def bits(v, key):
    """captured value -> integer text (bools 0/1, f32/f64 as bits; frameCounter is ToString("R") of a double)"""
    if isinstance(v, bool): return str(int(v))
    if isinstance(v, list): return "%d,%d" % (v[0], v[1])              # Vector2 as two f32 bit patterns
    if key in F64: return str(struct.unpack("<Q", struct.pack("<d", float(v)))[0])
    if isinstance(v, str):
        try: return str(int(v))
        except ValueError: return str(struct.unpack("<I", struct.pack("<f", float(v)))[0])
    return str(v)

WATCH_TYPE = 359

def main():
    D = json.load(open(sys.argv[1])); F = D["flat"]; w = D["watch"]; first = D["first"]; last = D["last"]
    out = []
    g = lambda k: F["get:" + k]; s = lambda k: F["st:" + k]
    f64 = lambda x: struct.unpack("<Q", struct.pack("<d", x))[0]
    f32 = lambda x: struct.unpack("<I", struct.pack("<f", x))[0]
    frames = F["arr:Terraria.Main:npcFrameCount"]
    nframes = [x for x in frames if not isinstance(x, list)][46]
    out.append("world %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d" % (
        s("Terraria.Main:maxTilesX"), s("Terraria.Main:maxTilesY"), f64(s("Terraria.Main:worldSurface")), f32(s("Terraria.Main:bottomWorld")),
        s("Terraria.NPC:activeRangeX"), s("Terraria.NPC:activeRangeY"), s("Terraria.NPC:activeTime"),
        g("Terraria.NPC:get_sWidth"), g("Terraria.NPC:get_sHeight"), 1 if s("Terraria.Main:dedServ") else 0, nframes,
        int(F["f%d.T.Terraria.Main:dayTime" % first]), int(s("Terraria.Main:eclipse")), int(s("Terraria.Main:slimeRain")),
        int(g("Terraria.Main:get_IsItStorming")), int(g("Terraria.Main:get_expertMode")), int(g("Terraria.Main:get_masterMode")),
        s("Terraria.Main:netMode")))
    ps = F.get("arr:Terraria.ID.NPCID+Sets:PrettySafe")
    if ps is not None:
        out.append("prettysafe %d" % [x for x in ps if not isinstance(x, list)][46])
    for name, key in [("tileSolid", "Terraria.Main:tileSolid"), ("tileSolidTop", "Terraria.Main:tileSolidTop"),
                      ("platforms", "Terraria.ID.TileID+Sets:Platforms"), ("tileDungeon", "Terraria.Main:tileDungeon"),
                      ("ignoredByNpcStepUp", "Terraria.ID.TileID+Sets:IgnoredByNpcStepUp"),
                      ("critterThatCanTurnOnPlayers", "Terraria.ID.NPCID+Sets:CritterThatCanTurnOnPlayers")]:
        v = F["arr:" + key]; n = [x for x in v if isinstance(x, list)][0][1]
        out.append("set %s %d %s" % (name, n, " ".join(str(x) for x in v if not isinstance(x, list))))
    x0, y0, x1, y1 = D["box"]
    out.append("box %d %d %d %d" % (x0, y0, x1, y1))
    stale = 0
    for key, t in F["tiles"].items():
        x, y = key.split(","); t = list(t) + [0] * (11 - len(t))
        if not t[1] and t[0] != 0: stale += 1
        if t[1] or t[5] or t[7]: out.append("tile %s %s %s" % (x, y, " ".join(str(int(v)) for v in t[:10])))
    pre = "f%d.R.b0." % first
    keys = [k[len(pre):] for k in F if k.startswith(pre)]
    missing = [f for f in FIELDS if f not in keys]
    assert not missing, missing
    # NPC.NewNPC(source, X, Y, 46, 0, ai0..ai3, target): the bottom and the ai arguments of the call
    pos = [struct.unpack("<f", struct.pack("<I", b & 0xFFFFFFFF))[0] for b in F[pre + "position"]]
    if not F[pre + "active"]:            # the slot is still empty before the birth frame: the first update is the birth
        born = [k for k in range(first, last + 1) if F["f%d.R.b0.active" % k]][0]
        pre = "f%d.R.b0." % born; first = born
        pos = [struct.unpack("<f", struct.pack("<I", b & 0xFFFFFFFF))[0] for b in F[pre + "position"]]
    out.append("spawn %d %d %d %s %s %s %s 255" % (w, int(pos[0]) + F[pre + "width"] // 2, int(pos[1]) + F[pre + "height"], F[pre + "ai0"], F[pre + "ai1"], F[pre + "ai2"], F[pre + "ai3"]))
    out.append("init " + " ".join("%s %s" % (f, bits(F[pre + f], f)) for f in FIELDS))
    changing = set()
    tab = lambda key: [F[key + "%d" % i] for i in range(56)]
    inext = 0; prev = tab("npcstream0.rng")
    def adv(t):
        nonlocal inext, prev
        if t != prev:
            n, inext = draws_between(inext, prev, t); assert n is not None
        prev = t; return inext
    for k in range(1, last + 1):
        adv(tab("f%d.n0.rng" % k))
        if k >= first:
            u0 = tab("f%d.R.u0.rng" % k); c0 = adv(u0); u1 = tab("f%d.R.u1.rng" % k)
            out.append("frame %d" % k)
            P = "f%d.P.pl." % k
            out.append("player %d %d %d %d %d %d %d %d %d %d %d %d %d %d" % (
                s("Terraria.Main:myPlayer"), F[P + "active"], F[P + "dead"], F[P + "ghost"], F[P + "position"][0], F[P + "position"][1],
                F[P + "width"], F[P + "height"], F[P + "aggro"], F[P + "itemAnimation"], F[P + "npcTypeNoAggro[%d]" % WATCH_TYPE],
                F[P + "<talkNPC>k__BackingField"], F[P + "stinky"], F[P + "tankPet"]))
            for i in range(40):
                q = "f%d.R.k0.n%d." % (k, i)
                if i == w or not F[q + "active"]: continue
                nid = F[q + "netID"]
                o = q if (q + "damage") in F else None
                if o is None:          # captures from before the hostile fields were recorded: friendly town NPCs only
                    assert F[q + "friendly"], (k, i, nid)
                damage = F[o + "damage"] if o else 0
                width = F[o + "width"] if o else 0
                height = F[o + "height"] if o else 0
                ntc = int(F[o + "noTileCollide"]) if o else 0
                out.append("other %d %d %d %d %d %d %d %d %d %d" % (i, ntype(nid), F[q + "friendly"], damage, F[q + "stinky"],
                           F[q + "position"][0], F[q + "position"][1], width, height, ntc))
            out.append("rng0 %d %s" % (c0, " ".join(str(x) for x in u0)))
            out.append("rng1 %s" % " ".join(str(x) for x in u1))
            out.append("near0 %d near1 %d" % (F["f%d.R.near0" % k], F["f%d.R.near1" % k]))
            b0 = "f%d.R.b0." % k; b1 = "f%d.R.b1." % k
            for key in F:
                if key.startswith(b1):
                    f = key[len(b1):]
                    if F[key] != F.get(b0 + f): changing.add(f)
            out.append("expect " + " ".join("%s %s" % (f, bits(F[b1 + f], f)) for f in FIELDS))
            adv(u1)
        adv(tab("f%d.n1.rng" % k))
    extra = sorted(changing - set(FIELDS))
    assert not extra, "fields changing inside UpdateNPC but not compared: %s" % extra
    open(sys.argv[2], "w").write("\n".join(out) + "\n")
    print("wrote %s: frames %d..%d, %d tile lines, fields that change inside UpdateNPC: %s; inactive tiles with a nonzero "
          "type in the box: %d" % (sys.argv[2], first, last, sum(1 for l in out if l.startswith("tile ")), sorted(changing), stale))

main()
