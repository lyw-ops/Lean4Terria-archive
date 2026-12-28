"""Controlled liquid scenarios for vanilla 1.4.5.8 (see liquidlib.py for the map legend)."""
O = (1000, 100)          # sky over seed42; the whole box (+4 margin) is replaced by fresh tiles

DAM = ["################",
       "#www...........#",
       "#www...........#",
       "#www...........#",
       "#www...........#",
       "################"]

SCENARIOS = [
    dict(name="fall_shaft", note="one full water cell falls 6 rows, then spreads on a 5-wide floor", origin=O, ticks=60, map=[
        "#######",
        "#..w..#",
        "#.....#",
        "#.....#",
        "#.....#",
        "#.....#",
        "#.....#",
        "#######"]),
    dict(name="spread_flat", note="one full cell spreading on a 25-wide floor: 2/3/4/5/7-cell averaging, <3 bias, evaporation", origin=O, ticks=150, map=[
        "###########################",
        "#............w............#",
        "###########################"]),
    dict(name="small_amounts", note="isolated small amounts 1, 2, 12, 40 on a floor (DelWater <2 / <20 branches)", origin=O, ticks=80, map=[
        "######################",
        "#....................#",
        "######################"], amounts={(3, 1): (1, 0), (8, 1): (2, 0), (13, 1): (12, 0), (18, 1): (40, 0)}),
    dict(name="pool_rest", note="saturated 6x3 pool at rest: kill counting and removal from the queue", origin=O, ticks=30, map=[
        "########",
        "#wwwwww#",
        "#wwwwww#",
        "#wwwwww#",
        "########"]),
    dict(name="dam_break", note="3x4 full column released into a 12-wide chamber", origin=O, ticks=200, map=DAM),
    dict(name="dam_break_reverse", note="same terrain, queue seeded in reverse row-major order (frame/queue order dependence)", origin=O,
         ticks=200, map=DAM, seed_order=sorted([(c, r) for r in range(1, 5) for c in range(1, 4)], key=lambda k: (-k[1], -k[0]))),
    dict(name="platform", note="water falls through a wood platform row (solidTop) and lands on stone", origin=O, ticks=60, map=[
        "#########",
        "#...w...#",
        "#.......#",
        "#=======#",
        "#.......#",
        "#########"]),
    dict(name="slopes_halfbricks", note="pool spreading against stone slopes and half bricks (treated as solid by Liquid)", origin=O, ticks=150, map=[
        "################",
        "#w.............#",
        "#ww....1.......#",
        "#www...#..h..2.#",
        "################"]),
    dict(name="actuated", note="actuated (inActive) stone row is not solid for liquid", origin=O, ticks=40, map=[
        "#######",
        "#..w..#",
        "#.aaa.#",
        "#.....#",
        "#######"]),
    dict(name="create_on_254", note="full cell above a 254 cell: num == 1 && liquid == 255 keeps the source (liquid created)", origin=O, ticks=20, map=[
        "###",
        "#w#",
        "#.#",
        "###"], amounts={(1, 2): (254, 0)}),
    dict(name="random_254", note="3-cell average rounding to 254 draws Main.rand(UpdateLiquid).Next(30)", origin=O, ticks=60, map=[
        "#####",
        "#...#",
        "#####"], amounts={(1, 1): (255, 0), (2, 1): (255, 0), (3, 1): (252, 0)}),
    dict(name="lava_spread", note="lava on a 13-wide floor: delay 5 between updates, LavaCheck", origin=O, ticks=120, map=[
        "###############",
        "#......L......#",
        "###############"]),
    dict(name="honey_spread", note="honey on a 13-wide floor: delay 10 between updates, HoneyCheck", origin=O, ticks=150, map=[
        "###############",
        "#......H......#",
        "###############"]),
    dict(name="water_lava_contact", note="water and lava meet: LiquidCheck -> obsidian (56)", origin=O, ticks=150, map=[
        "############",
        "#ww......LL#",
        "#ww......LL#",
        "############"]),
    dict(name="water_honey_contact", note="water and honey meet: LiquidCheck -> honey block (229)", origin=O, ticks=150, map=[
        "############",
        "#ww......HH#",
        "#ww......HH#",
        "############"]),
    dict(name="queue_slices", note="curMaxLiquid 35, cycles 7: 5 entries per call (queue slices; the queue peaks at 27, below the buffer threshold)", origin=O, ticks=200,
         map=DAM, curMaxLiquid=35),
    dict(name="buffer_overflow", note="curMaxLiquid 14, cycles 7: 2 entries per call; AddWater past curMaxLiquid - 1 goes to LiquidBuffer",
         origin=O, ticks=300, map=DAM, curMaxLiquid=14),
    dict(name="quick_settle", note="Liquid.quickSettle (cycles 1, curMaxLiquid = maxLiquid as Main.DoUpdate sets it)", origin=O, ticks=80,
         map=DAM, quickSettle=True),
    dict(name="bucket_seed", note="queue seeded by WorldGen.SquareTileFrame (as a bucket does) instead of AddWater", origin=O, ticks=60,
         map=DAM, seeding="bucket", seed_order=[(2, 2), (1, 4), (3, 1)]),
    dict(name="underworld_evap", note="water below UnderworldLayer loses 2 per update", origin=(1000, 1100), ticks=60, map=[
        "#########",
        "#ww...ww#",
        "#########"]),
    dict(name="shimmer_spread", note="shimmer: no delay, ShimmerCheck", origin=O, ticks=80, map=[
        "###############",
        "#......S......#",
        "###############"]),
]

# Real seed42 terrain (no FILL). Each dug cell becomes a fresh empty Tile followed by the 3x3 TileFrame
# KillTile ends with (vanilla WorldGen.SquareTileFrame), which is what queues the liquid next to the cut.
SCENARIOS.append(dict(
    name="real_pond_shaft", note="seed42 real terrain: 3x4 chamber dug under the floor of a surface pond (x 2013-2033, y 308-317)",
    origin=(0, 0), ticks=300, map=[""], seeding="bucket", real=dict(box=(1995, 296, 2050, 330)),
    seed_order=[(x, y) for y in range(318, 322) for x in range(2025, 2028)]))
SCENARIOS.append(dict(
    name="real_pond_channel", note="seed42 real terrain: 12-tile channel at y 315 from the pond into the cave system east of it",
    origin=(0, 0), ticks=400, map=[""], seeding="bucket", real=dict(box=(1990, 285, 2200, 430)),
    seed_order=[(x, 315) for x in range(2034, 2046)]))
