"""Green Slime scenarios.  All coordinates are tiles unless noted; the arena is carved in a private seed42 copy.

REGION (x0, y0, x1, y1) is cleared with Main.tile[x, y] = new Tile() (no tile, wall or liquid) and dumped after the
arena tiles are written; the Lean replay sees exactly that region and air outside it.  The arena walls (6 tiles
thick) and the 6-deep floor keep every collision scan of the slime inside REGION.

Stone (1) is solid; platforms are wood platforms (19, frameY 0).  The floor surface is row FLOOR (tiles FLOOR..FLOOR+5),
so a body standing on it has bottom = FLOOR * 16.  Above-surface scenarios rely on Main.worldSurface = 323 (seed42)."""
import random

REGION = (1928, 220, 2072, 296)
FLOOR = 290
LEFT_WALL, RIGHT_WALL = range(1934, 1940), range(2061, 2067)
STONE, PLATFORM = 1, 19
STAND_Y = FLOOR * 16 - 42.0          # player (42 px tall) standing on the floor

def px(tx): return tx * 16.0

def arena_tiles(sc):
    """(x, y, type, half, slope, frameX, frameY) for SETTILE"""
    out = []
    for x in range(REGION[0] + 6, REGION[2] - 5):
        for y in range(FLOOR, FLOOR + 6): out.append((x, y, STONE, False, 0, 0, 0))
    for x in list(LEFT_WALL) + list(RIGHT_WALL):
        for y in range(REGION[1], FLOOR): out.append((x, y, STONE, False, 0, 0, 0))
    for t in sc.get("tiles", []):
        x, y, typ = t[:3]
        half = len(t) > 3 and t[3] == "half"
        slope = t[3] if len(t) > 3 and isinstance(t[3], int) else 0
        out.append((x, y, typ, half, slope, 0, 0))
    return out

def player_input(sc, k):
    base = dict(x=px(2030), y=STAND_Y, dead=False, ghost=False, aggro=0, itemAnimation=0)
    base.update(sc["player"](k))
    return base

def events(sc, k):
    """[(field, kind, value)] written into the slime before UpdateNPC of frame k"""
    return sc.get("events", {}).get(k, [])

def hit(life, knock=None):
    """the fields NPC.StrikeNPC would leave behind, written as inputs (StrikeNPC itself is not run):
    life, justHit and optionally a knockback velocity (vx, vy)"""
    ev = [("life", "i32", life), ("justHit", "bool", True)]
    if knock is not None: ev.append(("velocity", "vec2", knock))
    return ev

def column(x0, y0, y1, typ=STONE): return [(x0, y, typ) for y in range(y0, y1 + 1)]
def row(x0, x1, y, typ=STONE): return [(x, y, typ) for x in range(x0, x1 + 1)]

def spawn_at(tx, floor=FLOOR): return (tx * 16 + 8, floor * 16)

# ---- seeds for the first-frame item roll (checked by the replay's own Rng; listed by outcome) -----------------
SEED_PLAIN = 20261117      # Next(20) != 0, Next(40) != 0 -> ai[1] = -1
SEEDS_ITEM = []            # filled by find_seeds() at import: Next(20) == 0 -> GenerateItemInsideBody
SEEDS_CLOUD = []           # Next(20) != 0, Next(40) == 0 -> 751 (above the surface)

class Rng:
    """Python twin of UnifiedRandom (seed + InternalSample + Next(max)); only used to pick seeds."""
    def __init__(self, seed):
        M = 2147483647
        a = [0] * 56
        mj = 161803398 - (M if seed == -2147483648 else abs(seed)); a[55] = mj; mk = 1
        for i in range(1, 55):
            ii = (21 * i) % 55; a[ii] = mk; mk = mj - mk
            if mk < 0: mk += M
            mj = a[ii]
        for _ in range(4):
            for i in range(1, 56):
                a[i] -= a[1 + (i + 30) % 55]
                if a[i] < 0: a[i] += M
        self.a, self.i = a, 0
    def sample(self):
        x = self.i + 1 if self.i + 1 <= 55 else 1
        y = x + 21 if x + 21 <= 55 else x + 21 - 55
        r = self.a[x] - self.a[y]
        if r == 2147483647: r -= 1
        if r < 0: r += 2147483647
        self.a[x] = r; self.i = x
        return r * 4.656612875245797e-10
    def next(self, n): return int(self.sample() * n)

def find_seeds():
    for s in range(1, 4000):
        r = Rng(s)
        if r.next(20) == 0:
            if len(SEEDS_ITEM) < 12: SEEDS_ITEM.append(s)
        elif r.next(40) == 0:
            if len(SEEDS_CLOUD) < 4: SEEDS_CLOUD.append(s)
    r = Rng(SEED_PLAIN); assert r.next(20) != 0 and r.next(40) != 0
find_seeds()

# ---- hand-written scenarios --------------------------------------------------------------------------------------
def at(tx, ty=None, **kw):
    d = dict(x=px(tx) if not isinstance(tx, float) else tx)
    if ty is not None: d["y"] = ty * 16.0 - 42
    d.update(kw)
    return d

def scenarios_hand():
    S = []
    def add(name, doc, frames, **kw):
        sc = dict(name=name, doc=doc, frames=frames, seed=kw.pop("seed", SEED_PLAIN), spawn=kw.pop("spawn", spawn_at(2000)))
        sc.update(kw); S.append(sc)
    add("day_passive_right", "day, full life, player to the right: one TargetClosest on frame 1, then hops right on the timer",
        900, player=lambda k: at(2030))
    add("day_passive_left", "day, full life, player to the left", 900, player=lambda k: at(1975))
    add("day_player_crosses", "day: the player jumps from right to left at frame 300; a passive slime keeps its direction",
        900, player=lambda k: at(2030) if k < 300 else at(1960))
    add("night_follow", "night: the slime retargets before each jump while the player switches sides every 150 frames",
        1200, day=False, player=lambda k: at(2035) if (k // 150) % 2 == 0 else at(1965))
    add("hurt_wake_day", "day: a hit at frame 250 (life 14 -> 9, justHit) makes the slime aggressive; player on the left",
        900, player=lambda k: at(1970), events={250: hit(9)})
    add("hurt_wake_right", "day: hit at frame 120 while the player is to the right, then the player moves left at 400",
        900, player=lambda k: at(2040) if k < 400 else at(1955), events={120: hit(13)})
    add("knockback_day", "day: hit at frame 200 with knockback (-4.5, -3) away from the player on the right: air drag 0.93",
        700, player=lambda k: at(2035), events={200: hit(9, (-4.5, -3.0)), 420: hit(6, (-3.0, -2.0))})
    add("knockback_into_pillar", "night: knockback into a 12-tile pillar on the left, then steering back towards the player",
        700, day=False, tiles=column(1990, 278, 289), spawn=spawn_at(1993), player=lambda k: at(2035),
        events={150: hit(10, (-6.0, -2.5)), 380: hit(7, (-5.0, -4.0))})
    add("dead_at_zero", "life set to 0 at frame 200 deactivates the slime on the next update", 260,
        player=lambda k: at(2030), events={200: [("life", "i32", 0)]})
    add("wall_turn_day", "day: a 12-tile wall at x=2012 between slime and player; the long jump ends where it began -> turn",
        1500, tiles=column(2012, 278, 289), player=lambda k: at(2040))
    add("wall_turn_night", "night: same wall, the slime retargets after each turn cool-down", 1500, day=False,
        tiles=column(2012, 278, 289), player=lambda k: at(2040))
    add("wall_adjacent_day", "day: slime spawned against a 12-tile wall on its right, player behind the wall", 900,
        tiles=column(2002, 278, 289), spawn=spawn_at(2001), player=lambda k: at(2030))
    add("pit_night", "night: slime in a 3-tile-wide pit with 12-tile walls, player above to the right", 1200, day=False,
        tiles=column(1996, 278, 289) + column(2000, 278, 289), spawn=spawn_at(1998), player=lambda k: at(2030))
    add("low_wall_hop", "night: a 2-tile wall the slime can clear with the long jump", 1200, day=False,
        tiles=column(2010, 288, 289), player=lambda k: at(2045))
    add("platform_up", "night: platform row y=285 x=1990..2030, player on it; the slime jumps through from below",
        1200, day=False, tiles=row(1990, 2030, 285, PLATFORM), player=lambda k: at(2010, 285))
    add("platform_down", "night: slime spawned on the platform (y=285), player on the floor below to the right",
        1200, day=False, tiles=row(1985, 2015, 285, PLATFORM), spawn=spawn_at(2000, 285), player=lambda k: at(2040))
    add("ceiling_bump", "night: a stone ceiling 3 tiles above the floor makes the jump hit its head (Collision.up)",
        900, day=False, tiles=row(1985, 2040, 286), player=lambda k: at(2035))
    add("half_and_slopes", "night: half bricks, slopes 1-4 and a 1-block step on the floor towards the player",
        1500, day=False, tiles=[(2006, 289, STONE, "half"), (2007, 289, STONE, "half"), (2010, 289, STONE, 2),
                                (2011, 289, STONE), (2012, 289, STONE), (2012, 288, STONE, 2), (2013, 289, STONE),
                                (2016, 289, STONE, 1), (2020, 288, STONE, 3), (2021, 288, STONE, 4)],
        player=lambda k: at(2045, 289))
    add("stairs_up", "night: a staircase of half bricks and blocks up to a ledge where the player stands", 1500, day=False,
        tiles=[(2008, 289, STONE, "half"), (2009, 289, STONE), (2010, 289, STONE), (2010, 288, STONE, "half"),
               (2011, 289, STONE), (2011, 288, STONE)] + [(x, y, STONE) for x in range(2012, 2025) for y in range(286, 290)],
        player=lambda k: at(2020, 286))
    add("sneaking_player", "night: player aggro -1000 and no item animation -> TargetClosest keeps the old facing", 900,
        day=False, player=lambda k: at(2035, aggro=-1000) if (k // 200) % 2 == 0 else at(1965, aggro=-1000))
    add("sneaking_attacking", "night: aggro -1000 but itemAnimation 10 -> facing is updated again", 900, day=False,
        player=lambda k: at(2035, aggro=-1000, itemAnimation=10) if (k // 200) % 2 == 0 else at(1965, aggro=-1000, itemAnimation=10))
    add("aggro_bonus", "night: aggro +400 (only the distance score changes with one player)", 600, day=False,
        player=lambda k: at(1960, aggro=400))
    add("player_dead", "night: the player is dead from frame 150 (not tracked; facing stays)", 700, day=False,
        player=lambda k: at(2035, dead=k >= 150) if k < 300 else at(1965, dead=True))
    add("player_ghost", "night: ghost player from frame 1 (never tracked, target falls back to 0)", 500, day=False,
        player=lambda k: at(2035, ghost=True))
    add("despawn_far", "player beyond NPC.activeRangeX: CheckActive deactivates the slime on frame 1", 5,
        player=lambda k: dict(x=px(2000) + 6000.0))
    add("offscreen_timeout", "player 1000 px above: inside the active range, off the screen rectangle; timeLeft 937 runs out",
        960, player=lambda k: dict(x=px(2000), y=STAND_Y - 1000.0))
    add("screen_return", "player off screen (1000 px above) for 300 frames, then back: timeLeft is refreshed to 750", 700,
        player=lambda k: dict(x=px(2000), y=STAND_Y - 1000.0) if k < 300 else at(2030))
    add("platform_stairs", "night: sloped platform stairs up to a platform on both sides, player on top", 1500, day=False,
        tiles=[(2008 + i, 289 - i, PLATFORM, 1) for i in range(6)] + row(2014, 2026, 284, PLATFORM)
              + [(2027 + i, 284 + i, PLATFORM, 2) for i in range(6)], player=lambda k: at(2020, 284))
    add("platform_stairs_down", "night: slime spawned on the platform top, player on the floor beyond the down stair", 1200,
        day=False, tiles=[(2008 + i, 289 - i, PLATFORM, 1) for i in range(6)] + row(2014, 2026, 284, PLATFORM)
                         + [(2027 + i, 284 + i, PLATFORM, 2) for i in range(6)],
        spawn=spawn_at(2018, 284), player=lambda k: at(2045))
    add("underground_day", "day with Main.worldSurface = 250 (arena below it): aggressive even at full life", 900,
        worldSurface=250.0, rockLayer=400.0, player=lambda k: at(1965) if k < 450 else at(2040))
    add("rock_layer", "Main.worldSurface = 200, rockLayer = 280: rock-layer item roll branch", 600,
        worldSurface=200.0, rockLayer=280.0, player=lambda k: at(2040))
    for i, s in enumerate(SEEDS_ITEM[:6]):
        add("item_roll_%d" % i, "seed %d: Next(20) == 0 -> GenerateItemInsideBody (surface)" % s, 400, seed=s,
            day=(i % 2 == 0), player=lambda k: at(2035))
    for i, s in enumerate(SEEDS_CLOUD[:2]):
        add("cloud_slime_%d" % i, "seed %d: ai[1] = 751, cloud slime falls slower (gravity * 0.6 less) and tints" % s, 700,
            seed=s, day=False, player=lambda k: at(2040))
    for i, s in enumerate(SEEDS_CLOUD[2:4] + SEEDS_ITEM[6:8]):
        add("underground_roll_%d" % i, "seed %d with worldSurface = 250: underground item roll (dirt/stone/wood)" % s, 500,
            seed=s, worldSurface=250.0, rockLayer=400.0, player=lambda k: at(2040))
    for name, sd, ws, rl, doc in [("underground_dirt", 45, 250.0, 400.0, "ai[1] = 2 (dirt): +9 on the ground timer"),
                                  ("underground_wood", 212, 250.0, 400.0, "ai[1] = 9 (wood): defense + 16"),
                                  ("rock_granite", 488, 200.0, 280.0, "ai[1] = 3086 (granite): defense + 16, knockBackResist 0"),
                                  ("rock_marble", 62, 200.0, 280.0, "ai[1] = 3081 (marble): defense + 16, knockBackResist 0"),
                                  ("rock_web_unsupported", 154, 200.0, 280.0,
                                   "ai[1] = 150 (cobweb slime places tiles): the port must stop and report it")]:
        add(name, "seed %d: %s" % (sd, doc), 500, seed=sd, day=False, worldSurface=ws, rockLayer=rl, player=lambda k: at(2040))
    return S

# ---- generated scenarios -----------------------------------------------------------------------------------------
def scenario_random(i, seed_base=7001):
    r = random.Random(seed_base + i)
    sx = r.randint(1960, 2040)
    tiles, used = [], set()
    def put(x, y, typ, extra=None):
        if abs(x - sx) <= 2 or (x, y) in used or not (1941 <= x <= 2059): return
        used.add((x, y)); tiles.append((x, y, typ) + ((extra,) if extra is not None else ()))
    for _ in range(r.randint(0, 5)):          # pillars
        x = r.randint(1945, 2055); h = r.randint(1, 6)
        for y in range(FLOOR - h, FLOOR): put(x, y, STONE)
    for _ in range(r.randint(0, 6)):          # floor bumps: half bricks and slopes
        put(r.randint(1945, 2055), FLOOR - 1, STONE, r.choice(["half", 1, 2, None, None]))
    for _ in range(r.randint(0, 2)):          # platforms
        y = r.randint(FLOOR - 7, FLOOR - 3); x0 = r.randint(1945, 2040)
        for x in range(x0, x0 + r.randint(3, 15)): put(x, y, PLATFORM)
    for _ in range(r.randint(0, 2)):          # ceilings / ledges
        y = r.randint(FLOOR - 9, FLOOR - 3); x0 = r.randint(1945, 2045)
        for x in range(x0, x0 + r.randint(2, 10)): put(x, y, STONE)
    tiles = [t[:3] + ((t[3],) if len(t) > 3 and t[3] is not None else ()) for t in tiles]
    day = r.random() < 0.5
    moves, k = [], 1
    while k < 700:
        tx = r.uniform(1945, 2058)
        moves.append((k, dict(x=round(tx * 16, 2), y=STAND_Y - 16 * r.choice([0, 0, 0, 2, 4]),
                              aggro=r.choice([0, 0, 0, -1000, 300]), itemAnimation=r.choice([0, 0, 5]),
                              dead=r.random() < 0.05)))
        k += r.randint(20, 160)
    def player(k):
        cur = moves[0][1]
        for start, m in moves:
            if start <= k: cur = m
        return dict(cur)
    ev = {}
    if r.random() < 0.5:
        knock = (round(r.uniform(-6, 6), 2), round(r.uniform(-5, 0), 2)) if r.random() < 0.6 else None
        ev[r.randint(10, 400)] = hit(r.randint(1, 13), knock)
    sc = dict(name="random_%02d" % i, doc="generated: pillars, bumps, platforms, ledges, moving player (Random(%d))" % (seed_base + i),
              frames=600, seed=r.randint(1, 10 ** 6), spawn=spawn_at(sx), tiles=tiles, day=day, player=player, events=ev)
    if r.random() < 0.25: sc.update(worldSurface=250.0, rockLayer=400.0)
    return sc

N_RANDOM = 40

def all_scenarios():
    return scenarios_hand() + [scenario_random(i) for i in range(N_RANDOM)]
