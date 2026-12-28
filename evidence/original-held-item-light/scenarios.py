"""Declared input timelines for Player.ItemCheck_EmitHeldItemLight. Nothing here is derived from an original output.

One tick = the declared Player fields written before the original calls of that update:
  hold "real":     Player.AnimatePlayerAndGetItemFrame(HeightOffsetHitboxCenter, item)  (GetDrawHitbox +
                   ItemCheck_ApplyHoldStyle, or ItemCheck_ApplyUseStyle while itemAnimation > 0), then
  hold "declared": Player.itemLocation written from the timeline instead,
  Player.ItemCheck_EmitHeldItemLight(item), and (updates) Dust.UpdateDust().
Every float is carried as its IEEE-754 single bit pattern so both sides read the identical value.
"""
import random
import struct

CANDLE, PLATINUM_CANDLE, WATER, PEACE, SHADOW = 105, 713, 148, 3117, 5322
TORCH = 8
GEM_TORCHES = list(range(427, 434))
TORCHES = [8] + GEM_TORCHES + [523, 974, 1245, 1333, 2274, 3004, 3045, 3114, 4383, 4384, 4385, 4386, 4387, 4388, 5293, 5353]
GLOWSTICK, STICKY, SPELUNKER, BOUNCY, FAIRY, RAINBOW = 282, 286, 3002, 3112, 4776, 5643
GLOWSTICKS = [GLOWSTICK, STICKY, SPELUNKER, BOUNCY, RAINBOW]
PICKAXE = 3509
ITEMS = sorted(set(TORCHES + [CANDLE, PLATINUM_CANDLE, WATER, PEACE, SHADOW, PICKAXE, FAIRY] + GLOWSTICKS))
SCREEN = (1920, 1080)
ZONES = ("ZoneShimmer", "ZoneDungeon", "ZoneLihzhardTemple", "ZoneGlowshroom", "ZoneHallow", "ZoneCorrupt",
         "ZoneCrimson", "ZoneSnow", "ZoneJungle", "ZoneDesert", "ZoneUndergroundDesert")


def f32(x):
    return struct.unpack("<I", struct.pack("<f", x))[0]


def vec(x, y):
    return [f32(x), f32(y)]


class Timeline:
    def __init__(self, name, description, seed, mode="client", hold="real", updates=True, dedServ=False,
                 position=(51200.0, 6400.0), screen=None, prefix=0, free=(), statics=None):
        self.position = list(position)
        cam = screen if screen else (position[0] + 10 - SCREEN[0] // 2, position[1] + 21 - SCREEN[1] // 2)
        st = dict(discoR=255, discoG=40, discoB=120, demonTorch=f32(0.25), mouseTextColor=200,
                  worldSurface=380.0, maxTilesY=1200, remixWorld=False)
        st.update(statics or {})
        self.sc = dict(name=name, description=description, seed=seed, mode=mode, hold=hold, updates=updates,
                       dedServ=dedServ, screen=[f32(cam[0]), f32(cam[1]), SCREEN[0], SCREEN[1]],
                       occupied=dict(prefix=prefix, free=list(free)), statics=st, ticks=[])

    def tick(self, item, n=1, move=(0.0, 0.0), velocity=None, direction=1, gravDir=1.0, anim=None, animMax=0,
             wet=False, pulley=False, happy=False, stealth=1.0, gfx=0.0, rot=0.0, biome=False, zones=(),
             loc=None, at=None):
        """anim: None (0), an int held for the n ticks, or 'swing' (animMax-1 ... 0 as ItemCheck leaves it)."""
        for i in range(n):
            if at is not None and i == 0:
                self.position = list(at)
            self.position[0] += move[0]
            self.position[1] += move[1]
            v = velocity if velocity is not None else move
            a = 0 if anim is None else (max(animMax - 1 - i, 0) if anim == "swing" else anim)
            t = dict(item=item, position=vec(*self.position), velocity=vec(*v), direction=direction,
                     gravDir=f32(gravDir), itemAnimation=a, itemAnimationMax=animMax if a > 0 else 0, wet=wet,
                     pulley=pulley, happyFunTorchTime=happy, stealth=f32(stealth), gfxOffY=f32(gfx),
                     fullRotation=f32(rot), biomeTorches=biome, zones={z: z in zones for z in ZONES})
            if self.sc["hold"] == "declared":
                l = loc if loc is not None else (self.position[0] + 10 + 9 * direction, self.position[1] + 24)
                t["itemLocation"] = vec(*l)
            self.sc["ticks"].append(t)
        return self


def candle_walk(tl, item, swing=15):
    """A long mixed timeline for one candle-like item: idle, both directions, walking, falling, gravity flip,
    wet, pulley, stealth, placement swings (bound 7), sub-pixel positions and gfxOffY."""
    tl.tick(item, 120)
    tl.tick(item, 120, direction=-1)
    tl.tick(item, 60, move=(3.0, 0.0))
    tl.tick(item, 60, move=(-2.5, 0.0), direction=-1)
    tl.tick(item, 30, move=(1.25, -4.5))
    tl.tick(item, 30, move=(0.0, 6.0), velocity=(0.0, 6.0), direction=-1)
    tl.tick(item, 40, gravDir=-1.0)
    tl.tick(item, 40, gravDir=-1.0, direction=-1, move=(-0.75, 0.0))
    tl.tick(item, 40, wet=True)
    tl.tick(item, 40, wet=True, direction=-1)
    tl.tick(item, 25, pulley=True)
    tl.tick(item, 25, stealth=0.5)
    tl.tick(item, 25, stealth=1.0)
    for d in (1, -1, 1, -1):
        tl.tick(item, swing, anim="swing", animMax=swing, direction=d)
        tl.tick(item, 7, direction=d)
    tl.tick(item, 45, anim=3, animMax=15, gravDir=-1.0)
    tl.tick(item, 40, gfx=-6.0, move=(0.37, 0.0))
    tl.tick(item, 40, gfx=4.0, direction=-1, move=(-0.61, 0.13))
    tl.tick(item, 60)
    return tl


def all_scenarios():
    out = []

    def add(tl):
        out.append(tl.sc)
        return tl

    # ---- client path: real NewDust + UpdateDust ----
    candle_walk(add(Timeline("client-water-candle", "Water Candle 148, real desktop dust", 148)), WATER)
    candle_walk(add(Timeline("client-peace-candle", "Peace Candle 3117, real desktop dust", 3117)), PEACE)
    candle_walk(add(Timeline("client-shadow-candle", "Shadow Candle 5322 (light only)", 5322)), SHADOW)
    candle_walk(add(Timeline("client-candle", "Candle 105, real desktop dust", 105)), CANDLE)
    candle_walk(add(Timeline("client-platinum-candle", "Platinum Candle 713", 713)), PLATINUM_CANDLE)
    candle_walk(add(Timeline("client-torch", "Torch 8 (dust 6), bound 30 / 7", 8)), TORCH)
    tl = add(Timeline("client-every-torch", "every Sets.Torches item, 150 ticks each incl. wet and swing", 1001))
    for item in TORCHES:
        tl.tick(item, 60)
        tl.tick(item, 30, direction=-1, move=(-1.5, 0.0))
        tl.tick(item, 15, wet=True)
        tl.tick(item, 15, anim="swing", animMax=15)
        tl.tick(item, 10, happy=True)
        tl.tick(item, 10, pulley=True)
        tl.tick(item, 10, stealth=0.25)
    tl = add(Timeline("client-biome-torch", "Torch 8 with biome torches in every BiomeTorchHoldStyle branch", 1002))
    for zones, at in [((), None), (("ZoneShimmer",), None), (("ZoneDungeon",), None), (("ZoneLihzhardTemple",), None),
                      ((), (51200.0, 16200.0)), (("ZoneGlowshroom",), (51200.0, 6400.0)), (("ZoneHallow",), None),
                      (("ZoneCorrupt",), None), (("ZoneCrimson",), None), (("ZoneSnow",), None), (("ZoneJungle",), None),
                      (("ZoneDesert",), (51200.0, 5000.0)), (("ZoneDesert",), (51200.0, 6400.0)),
                      (("ZoneUndergroundDesert",), None), (("ZoneDungeon", "ZoneShimmer", "ZoneSnow"), None)]:
        tl.tick(TORCH, 45, biome=True, zones=zones, at=at)
        tl.tick(TORCH, 15, biome=False, zones=zones, direction=-1)
        tl.tick(433, 10, biome=True, zones=zones)
    tl = add(Timeline("client-biome-torch-remix", "desert branch with Main.remixWorld", 1003, statics=dict(remixWorld=True)))
    tl.tick(TORCH, 60, biome=True, zones=("ZoneDesert",))
    tl = add(Timeline("client-glowsticks", "glowsticks: light only, spelunker timer", 1004))
    for item in GLOWSTICKS + [FAIRY]:
        tl.tick(item, 25)
        tl.tick(item, 25, direction=-1, move=(-2.0, 1.0))
        tl.tick(item, 10, pulley=True)
        tl.tick(item, 15, anim="swing", animMax=15)
        tl.tick(item, 10, gravDir=-1.0)
    tl = add(Timeline("client-switching", "items switched every few ticks, random declared motion", 1005))
    rnd = random.Random(20261118)
    pool = [WATER, PEACE, SHADOW, CANDLE, TORCH, 427, 523, 3045, 4383, 5353, PICKAXE, GLOWSTICK]
    for _ in range(260):
        item = rnd.choice(pool)
        swing = rnd.choice([None, None, None, 5])
        tl.tick(item, rnd.randint(1, 9), move=(rnd.choice([0.0, 0.0, 1.5, -1.5, 3.25]), rnd.choice([0.0, 0.0, -2.0, 0.4])),
                direction=rnd.choice([1, -1]), gravDir=rnd.choice([1.0, 1.0, 1.0, -1.0]), wet=rnd.random() < 0.15,
                pulley=rnd.random() < 0.05, stealth=rnd.choice([1.0, 1.0, 1.0, 0.9]),
                anim=None if item == PICKAXE else swing, animMax=15)
    tl = add(Timeline("client-rotation", "nonzero fullRotation and gfxOffY through RotatedRelativePoint", 1006))
    for rot in (0.0, 0.35, -1.2, 3.1415927, 6.0):
        for item in (WATER, PEACE, TORCH, SHADOW):
            tl.tick(item, 20, rot=rot, gfx=2.0)
            tl.tick(item, 20, rot=rot, direction=-1, gravDir=-1.0)
    tl = add(Timeline("client-torch-types-long", "every torch: 90 idle updates and 14 placement swings", 1007))
    for item in TORCHES:
        tl.tick(item, 90)
        for k in range(14):
            tl.tick(item, 15, anim="swing", animMax=15, direction=-1 if k % 2 else 1)
    tl = add(Timeline("client-water-candle-long", "Water Candle held still for 3000 updates", 1008))
    tl.tick(WATER, 3000)
    tl = add(Timeline("client-peace-candle-long", "Peace Candle held still, facing left, for 3000 updates", 1009))
    tl.tick(PEACE, 3000, direction=-1)
    tl = add(Timeline("client-bottom-edge", "player 40 px above the bottom of the screen: falling dust leaves it", 1010,
                      screen=(51200.0 + 10 - 960, 6400.0 + 82 - 1080)))
    for item in (WATER, PEACE, TORCH, CANDLE, 2274, 3004):
        tl.tick(item, 60)
        for k in range(12):
            tl.tick(item, 15, anim="swing", animMax=15, direction=-1 if k % 3 == 0 else 1)
        tl.tick(item, 60, move=(0.0, 1.0))
        tl.tick(item, 60, move=(0.0, -1.0))
    # ---- client path: viewport and pool pressure (no UpdateDust: the declared filler stays) ----
    tl = add(Timeline("client-offscreen", "screen far away: NewDust refuses before any draw", 2001, updates=False,
                      screen=(200000.0, 6400.0)))
    for item in (WATER, PEACE, TORCH, CANDLE):
        tl.tick(item, 80)
    tl = add(Timeline("client-edge", "player walks out through the 400 px NewDust margin", 2002, updates=False,
                      screen=(51200.0, 6400.0)))
    tl.tick(WATER, 200, move=(-8.0, 0.0), at=(51400.0, 6600.0))
    tl.tick(PEACE, 200, move=(8.0, -4.0), direction=-1)
    for name, prefix, free, seed in [("client-pool-full", 6000, (), 2003), ("client-pool-last", 6000, (5999,), 2004),
                                     ("client-pool-first", 6000, (0,), 2005), ("client-pool-50", 3200, (3001, 3100), 2006),
                                     ("client-pool-60", 3700, (3601, 3650), 2007), ("client-pool-70", 4300, (4201, 4250), 2008),
                                     ("client-pool-80", 4900, (4801, 4850), 2009), ("client-pool-90", 5500, (5401, 5450), 2010),
                                     ("client-pool-boundary", 3001, (3000,), 2011)]:
        tl = add(Timeline(name, f"declared filler in slots < {prefix} except {list(free)}", seed, updates=False,
                          prefix=prefix, free=free))
        for item in (WATER, PEACE, TORCH, CANDLE, 3045):
            tl.tick(item, 120)
            tl.tick(item, 60, direction=-1, anim=4, animMax=15)
    # ---- host path: NewDust returns its sentinel ----
    for mode, ded in (("sentinel-gameMenu", True), ("sentinel-netMode2", True), ("sentinel-gameMenu", False)):
        name = f"host-{mode}-{'dedServ' if ded else 'window'}"
        tl = add(Timeline(name, "sentinel NewDust; dedServ changes ApplyHoldStyle / ApplyUseStyle", 3000 + len(out),
                          mode=mode, dedServ=ded, updates=False))
        for item in (WATER, PEACE, SHADOW, TORCH, CANDLE, 3045, GLOWSTICK, SPELUNKER, PICKAXE):
            tl.tick(item, 90)
            tl.tick(item, 60, direction=-1, move=(-1.0, 0.0))
            if item != PICKAXE:
                tl.tick(item, 30, anim="swing", animMax=15)
            tl.tick(item, 20, wet=True)
            tl.tick(item, 10, pulley=True)
            tl.tick(item, 10, stealth=0.0)
    tl = add(Timeline("host-declared-location", "declared itemLocation, sentinel NewDust", 3100, mode="sentinel-netMode2",
                      hold="declared", dedServ=True, updates=False))
    for item in [WATER, PEACE, SHADOW] + TORCHES + [CANDLE, PLATINUM_CANDLE]:
        tl.tick(item, 40)
        tl.tick(item, 20, direction=-1, anim=9, animMax=15)
    return out


def smoke():
    tl = Timeline("smoke", "smoke test", 1)
    tl.tick(WATER, 5).tick(PEACE, 5, direction=-1).tick(TORCH, 5).tick(SPELUNKER, 12).tick(WATER, 3, anim="swing", animMax=15)
    return [tl.sc]


def fairy():
    """Trial only: the Fairy Glowstick runs Utils.FloodFillTile over Main.tile."""
    tl = Timeline("fairy", "Fairy Glowstick 4776", 4776)
    tl.tick(FAIRY, 20).tick(FAIRY, 20, direction=-1, move=(-1.0, 0.0))
    return [tl.sc]
