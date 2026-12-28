"""Scenario fixtures for capture.py. All positions are tiles of the private seed42 copy (4200 x 1200, worldSurface 323,
rockLayer 419, oceanLevel 411, treeX = [2759, 4200, 4200]). A scenario clears its box first, so only the listed tiles
exist inside it. Fixture tiles are placed row by row inside the 169 x 124 zone box around TileCenter."""
BG_FIELDS = ["treeBG1", "treeBG2", "treeBG3", "treeBG4", "corruptBG", "crimsonBG", "hallowBG", "desertBG", "jungleBG",
             "oceanBG", "snowBG", "mushroomBG"]
WORLDINFO_FIELDS = [("Terraria.Main", "maxTilesX", "i32"), ("Terraria.Main", "maxTilesY", "i32"),
                    ("Terraria.Main", "worldSurface", "f64"), ("Terraria.Main", "rockLayer", "f64")] + \
                   [("Terraria.WorldGen", f, "i32") for f in BG_FIELDS]

SKY = (1500, 200)          # forest sky (screen tile x < treeX[0] = 2759 -> style 0), overworld height
SKY10 = (2900, 200)        # forest sky right of treeX[0] -> style 10
DEEP = (1500, 600)         # cavern, below rockLayer + 40
BEACH = (200, 300)         # x < 380 and y <= oceanLevel 411
FLAGS = dict(bloodMoon=False, dayTime=True, remixWorld=False, infectedSeed=False, lowTiles=False)

class Fix:
    """row-major placement inside the zone box: rows from tc.y - 60 downwards, 160 tiles per row from tc.x - 80"""
    def __init__(self, tc, width=160, top=-60):
        self.tc, self.w, self.x0, self.y = tc, width, tc[0] - width // 2, tc[1] + top
        self.i, self.tiles = 0, []
    def add(self, typ, n, fx=0, fy=0):
        for _ in range(n):
            self.tiles.append((self.x0 + self.i % self.w, self.y + self.i // self.w, typ, fx, fy)); self.i += 1
        return self
    def newrow(self):
        if self.i % self.w: self.i += self.w - self.i % self.w
        return self
    def at(self, x, y, typ, fx=0, fy=0):
        self.tiles.append((x, y, typ, fx, fy)); return self

def center_px(tc, dx=8.0, dy=8.0): return (tc[0] * 16 + dx, tc[1] * 16 + dy)

def frames_at(points, screen):
    """points: list of player centers (px); the camera is centred on the player like Main.screenPosition"""
    return [(x, y, x - screen[0] // 2, y - screen[1] // 2) for x, y in points]

def static(world, name, tc, fix=None, flags=None, bg0=(0, 0, 10), n=2, screen=(1920, 1080), bgs=None, doc="",
           clear=None, liquids=None, px=None):
    """bg0 = (bgStyle, bgDelay, instantBGTransitionCounter); the default 10 is what Main.BlackFadeCameraTeleport sets,
    so bgStyle follows the preferred style at once and the static scenarios read the steady water style."""
    f = dict(FLAGS); f.update(flags or {})
    b = {k: world[k] for k in BG_FIELDS}; b.update(bgs or {})
    c = px or center_px(tc)
    return dict(name=name, doc=doc, clear=clear or (tc[0] - 110, tc[1] - 90, tc[0] + 110, tc[1] + 90),
                tiles=(fix.tiles if fix else []), liquids=liquids or [], flags=f, backgrounds=b, bg0=list(bg0),
                screen=list(screen), frames=frames_at([c] * n, screen))

def moving(world, name, points, clear, fix, flags=None, bg0=(0, 0, 0), screen=(1920, 1080), bgs=None, doc=""):
    f = dict(FLAGS); f.update(flags or {})
    b = {k: world[k] for k in BG_FIELDS}; b.update(bgs or {})
    return dict(name=name, doc=doc, clear=clear, tiles=fix.tiles, liquids=[], flags=f, backgrounds=b, bg0=list(bg0),
                screen=list(screen), frames=frames_at(points, screen))

# --- groups -------------------------------------------------------------------------------------------------------
def g_thresholds(w):
    S = []
    def one(name, adds, tc=SKY, **kw):
        fx = Fix(tc)
        for typ, n in adds: fx.add(typ, n).newrow()
        S.append(static(w, name, tc, fx, **kw))
    one("forest_empty", [])
    for nm, typ, thr in [("snow", 147, 1500), ("desert", 53, 1500), ("corrupt", 23, 300), ("crimson", 199, 300),
                         ("hallow", 109, 125), ("jungle", 60, 140), ("mushroom", 70, 100)]:
        one("%s_%d" % (nm, thr - 1), [(typ, thr - 1)]); one("%s_%d" % (nm, thr), [(typ, thr)])
    one("snow_mix_ice_1500", [(147, 1000), (161, 500)])
    one("jungle_lihzahrd_140", [(226, 140)])                         # 226 counts as jungle (not in remix)
    one("corrupt_ebonsand_300", [(112, 300)])                        # ebonsand: evil and sand
    one("corrupt_310_sunflower1", [(23, 310), (27, 1)])              # -10 per sunflower
    one("corrupt_310_sunflower2", [(23, 310), (27, 2)])
    one("infected_330_sunflower1", [(23, 330), (27, 1)], flags=dict(infectedSeed=True))   # -30 per sunflower
    one("infected_330_sunflower2", [(23, 330), (27, 2)], flags=dict(infectedSeed=True))
    one("cancel_hallow200_corrupt100", [(109, 200), (23, 100)])
    one("cancel_hallow250_crimson100", [(109, 250), (199, 100)])
    one("cancel_corrupt400_hallow100", [(23, 400), (109, 100)])
    one("corrupt300_crimson300", [(23, 300), (199, 300)])
    one("corrupt300_crimson301", [(23, 300), (199, 301)])
    one("jungle140_snow1500", [(60, 140), (147, 1500)])
    one("hallow125_snow1500", [(109, 125), (147, 1500)])
    one("corrupt300_jungle140", [(23, 300), (60, 140)])
    one("crimson300_jungle140", [(199, 300), (60, 140)])
    one("glowshroom_desert", [(70, 100), (53, 1500)])
    one("desert_corrupt", [(53, 1500), (23, 300)])
    one("desert_crimson", [(53, 1500), (199, 300)])
    one("desert_hallow", [(53, 1500), (109, 125)])
    one("desert_corrupt_crimson_tie", [(53, 1500), (23, 300), (199, 300)])
    one("forest_treeX_left", [], tc=(2758, 200))
    one("forest_treeX_right", [], tc=(2759, 200))
    return S

def g_fountains(w):
    S = []
    def fnt(name, items, tc=SKY, adds=(), **kw):
        fx = Fix(tc)
        for typ, n in adds: fx.add(typ, n).newrow()
        for (dx, dy, frx, fry) in items: fx.at(tc[0] + dx, tc[1] + dy, 207, frx, fry)
        S.append(static(w, name, tc, fx, **kw))
    for k in range(10):
        fnt("fountain_style%d" % k, [(5, 10, 36 * k, 72)])
        fnt("fountain_style%d_right_lower" % k, [(5, 10, 36 * k + 18, 90)])
    fnt("fountain_off_frameY54", [(5, 10, 36 * 3, 54)])
    fnt("fountain_invalid_frameX360", [(5, 10, 360, 72)])
    fnt("fountain_two_columns", [(-20, 10, 36 * 1, 72), (20, 10, 36 * 2, 72)])         # later column wins
    fnt("fountain_two_columns_swap", [(-20, 10, 36 * 2, 72), (20, 10, 36 * 1, 72)])
    fnt("fountain_same_column", [(7, -5, 36 * 4, 72), (7, 30, 36 * 6, 72)])          # lower row wins
    fnt("fountain_valid_then_invalid", [(-20, 10, 36 * 5, 72), (20, 10, 400, 108)])  # last one writes -1
    fnt("fountain_invalid_then_valid", [(-20, 10, 400, 108), (20, 10, 36 * 5, 72)])
    fnt("fountain_on_snow", [(5, 10, 36 * 7, 72)], adds=[(147, 1500)])
    fnt("fountain_bloodmoon", [(5, 10, 36 * 8, 72)], flags=dict(bloodMoon=True, dayTime=False))
    fnt("fountain_outside_visual_small_screen", [(60, 0, 36 * 2, 72)], screen=(800, 600))   # in zone box, not lit
    fnt("fountain_inside_visual_small_screen", [(30, 0, 36 * 2, 72)], screen=(800, 600))
    fnt("fountain_outside_zone_inside_visual", [(87, 0, 36 * 9, 72)])                 # lit area is wider than zone box
    fnt("fountain_beyond_visual", [(105, 0, 36 * 9, 72)])
    return S

def g_transitions(w):
    S = []
    tc = SKY; cx, cy = center_px(tc)
    far = (tc[0] + 400, tc[1])                                      # a second fixture 400 tiles to the right
    # snow field around `far`
    def snowfield(fx, at):
        sub = Fix(at)
        sub.add(147, 1600)
        fx.tiles += sub.tiles
        return fx
    clear = (tc[0] - 110, tc[1] - 90, far[0] + 110, far[1] + 90)
    fx = snowfield(Fix(tc), far)
    fpx = center_px(far)
    S.append(moving(w, "tr_forest_to_snow", [fpx] * 100, clear, fx, bg0=(0, 0, 0),
                    doc="stand in snow from bgStyle 0: 30 frames of bgDelay, switch on frame 31, then -60 cool-down"))
    S.append(moving(w, "tr_snow_back_to_forest", [fpx] * 40 + [(cx, cy)] * 140, clear, fx, bg0=(0, 0, 0),
                    doc="switch to snow, go back to forest during the cool-down, then 61 frames towards forest"))
    S.append(moving(w, "tr_oscillate", [fpx] * 20 + [(cx, cy)] * 10 + [fpx] * 25 + [(cx, cy)] * 3 + [fpx] * 15,
                    clear, fx, bg0=(0, 0, 0), doc="bgDelay rises in snow and falls back in the forest"))
    p10 = center_px(SKY10)
    clear10 = (SKY10[0] - 110, SKY10[1] - 90, SKY10[0] + 110, SKY10[1] + 90)
    S.append(moving(w, "tr_forest0_to_forest10_diff", [p10] * 70, clear10, Fix(SKY10), bg0=(0, 0, 0),
                    bgs=dict(treeBG1=9, treeBG2=1), doc="forest to forest, different tree background: 60 frames"))
    S.append(moving(w, "tr_forest0_to_forest10_same", [p10] * 5, clear10, Fix(SKY10), bg0=(0, 0, 0),
                    bgs=dict(treeBG1=9, treeBG2=9), doc="same tree background: instant (instantBGTransitionCounter)"))
    S.append(moving(w, "tr_snow_to_forest10_same", [p10] * 70, clear10, Fix(SKY10), bg0=(7, 0, 0),
                    bgs=dict(treeBG1=9, treeBG2=9), doc="snow to forest is never instant: 61 frames, then bgDelay 0"))
    # walk right into a snow field: the zone box gains snow columns as the player moves 4 px per frame
    start = (tc[0], tc[1]); field_x0 = tc[0] + 100
    fw = Fix(start)
    for x in range(field_x0, field_x0 + 60):
        for y in range(tc[1] - 62, tc[1] + 62): fw.at(x, y, 147)
    pts = [(cx + 4.0 * k, cy) for k in range(260)]
    S.append(moving(w, "tr_walk_into_snow", pts, (tc[0] - 110, tc[1] - 90, field_x0 + 60 + 110, tc[1] + 90), fw,
                    bg0=(0, 0, 0), doc="snow count crosses 1500 while walking, then the 30-frame delay"))
    # walking with sub-tile steps and a camera that is not centred: rescans every frame (center changes)
    pts2 = [(cx + 0.37 * k, cy - 0.5 * k) for k in range(40)]
    sc = moving(w, "tr_fractional_walk", pts2, (tc[0] - 110, tc[1] - 90, tc[0] + 110, tc[1] + 90), Fix(tc).add(147, 1500),
                bg0=(0, 0, 0))
    sc["frames"] = [(x, y, x - 960.25, y - 500.75) for x, y, _, _ in sc["frames"]]
    S.append(sc)
    return S

def g_extras(w):
    S = []
    def one(name, adds, tc=SKY, **kw):
        fx = Fix(tc)
        for typ, n in adds: fx.add(typ, n).newrow()
        S.append(static(w, name, tc, fx, **kw))
    # blood moon
    one("bloodmoon_night_forest", [], flags=dict(bloodMoon=True, dayTime=False))
    one("bloodmoon_day_forest", [], flags=dict(bloodMoon=True, dayTime=True))
    one("night_forest_no_bloodmoon", [], flags=dict(bloodMoon=False, dayTime=False))
    one("bloodmoon_night_snow", [(147, 1500)], flags=dict(bloodMoon=True, dayTime=False))
    one("bloodmoon_night_underground", [], tc=DEEP, flags=dict(bloodMoon=True, dayTime=False))
    # depth (worldSurface 323, rockLayer 419, rockLayer + 40 = 459)
    for y in (323, 324, 419, 420, 459, 460):
        one("depth_y%d" % y, [], tc=(1500, y))
    one("depth_glowshroom_y459", [(70, 100)], tc=(1500, 459))
    one("depth_glowshroom_y460", [(70, 100)], tc=(1500, 460))
    one("depth_desert_underground", [(53, 1500)], tc=(1500, 400))            # bgStyle 2 below surface -> 12
    one("depth_snow_underground", [(147, 1500)], tc=DEEP)
    one("depth_underworld_jungle", [(60, 200)], tc=(1500, 1050))              # jungle needs !ZoneUnderworldHeight
    one("depth_underworld_empty", [], tc=(1500, 1050))
    # remix
    R = dict(remixWorld=True)
    one("remix_surface", [], flags=R)
    for y in (330, 419, 420, 460):
        one("remix_y%d" % y, [], tc=(1500, y), flags=R)
    one("remix_lihzahrd_140", [(226, 140)], flags=R)
    one("remix_474_300", [(474, 300)], flags=R)
    one("remix_195_300", [(195, 300)], flags=R)
    one("noremix_474_300", [(474, 300)])
    one("noremix_195_300", [(195, 300)])
    one("remix_desert_underground", [(53, 1500)], tc=(1500, 400), flags=R)  # bgStyle 2 -> 6 in remix
    # sky islands world (Skyblock.lowTiles)
    L = dict(lowTiles=True)
    one("skyblock_snow_299", [(147, 299)], flags=L)
    one("skyblock_snow_300", [(147, 300)], flags=L)
    one("skyblock_desert_299", [(53, 299)], flags=L)
    one("skyblock_desert_300", [(53, 300)], flags=L)
    # water style 10 (crimson) from every source
    one("style10_crimson", [(199, 300)])
    one("style10_corrupt_crimson_more_blood", [(23, 300), (199, 301)])
    one("style10_desert_crimson", [(53, 1500), (199, 300)])
    one("style10_beach_crimson", [(199, 300)], tc=BEACH, clear=(0, BEACH[1] - 90, BEACH[0] + 110, BEACH[1] + 90))
    fx = Fix(SKY).at(SKY[0] + 5, SKY[1] + 10, 207, 36 * 5, 72)
    S.append(static(w, "style10_fountain", SKY, fx))
    # beach / ocean
    BC = (0, BEACH[1] - 90, BEACH[0] + 110, BEACH[1] + 90)
    one("beach_plain", [], tc=BEACH, clear=BC)
    one("beach_hallow", [(109, 125)], tc=BEACH, clear=BC)
    one("beach_corrupt", [(23, 300)], tc=BEACH, clear=BC)
    one("beach_honey_400", [(229, 400)], tc=BEACH, clear=BC)
    one("beach_honey_401", [(229, 401)], tc=BEACH, clear=BC)
    one("beach_edge_x379", [], tc=(379, 300), clear=(0, 210, 379 + 110, 390))
    one("beach_edge_x380", [], tc=(380, 300), clear=(0, 210, 380 + 110, 390))
    one("beach_depth_y411", [], tc=(200, 411), clear=(0, 321, 310, 501))
    one("beach_depth_y412", [], tc=(200, 412), clear=(0, 322, 310, 502))
    one("beach_right_edge", [], tc=(4200 - 300, 300), clear=(4200 - 410, 210, 4199, 390))
    # ocean sand: desert sand inside oceanDepths does not count for the desert
    fx = Fix((420, 300))
    for x in range(336, 380):
        for y in range(240, 270): fx.at(x, y, 53)              # 44 x 30 = 1320 ocean sand
    fx.add(53, 1500)                                            # rows at y 240.. from x 340: mixes both sides
    S.append(static(w, "ocean_sand_split", (420, 300), fx, clear=(300, 210, 540, 390)))
    one("ocean_ebonsand_not_desert_sand", [(112, 1500)], tc=(420, 300), clear=(300, 210, 540, 390))
    return S

GROUPS = {"thresholds": g_thresholds, "fountains": g_fountains, "transitions": g_transitions, "extras": g_extras}
