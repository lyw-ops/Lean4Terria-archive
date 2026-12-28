"""Normal-bucket scenarios (205 / 206 / 207 / 1128) for the vanilla probe and the Lean replay.

Shelf arena (arena.py): stone floor at world y 110 (row 10), player body x 1008..1009, y 107..109.
Pits are cut into the floor; `amounts` puts exact liquid amounts (not queued, so they stay put until an
edit queues them).  Frames: (count, keys, mouse tile).
"""
from arena import shelf, basin, ORIGIN, FLOOR, STAND

M = ("MouseLeft",)
R = ("MouseRight",)
PIT = basin(11, 13, 10, 11, ".")


def sc(name, inv, features=(), amounts=None, frames=(), mouse=None, settle=2, note="", inventory_open=None):
    return dict(name=name, note=note, inventory_open=bool(mouse) if inventory_open is None else inventory_open, stand=STAND, floor=FLOOR, inv=inv, mouse=mouse, settle=settle,
                arena=dict(origin=ORIGIN, map=shelf(features=features), amounts=amounts or {}), frames=list(frames))


DIRT_FULL = [(i, 2, 9999) for i in range(1, 50)]

NORMAL = [
    sc("scoop_water", [(0, 205, 3)], basin(11, 13, 10, 11, "w"), frames=[(40, M, (1012, 110))],
       note="hold: three scoops, autoReuse, water buckets stack in slot 1, last empty bucket used up"),
    sc("scoop_lava", [(0, 205, 2)], basin(11, 13, 10, 11, "L"), frames=[(30, M, (1012, 111))]),
    sc("scoop_honey", [(0, 205, 2)], basin(11, 13, 10, 11, "H"), frames=[(30, M, (1012, 111))]),
    sc("scoop_shimmer", [(0, 205, 2)], basin(11, 13, 10, 11, "S"), frames=[(24, M, (1012, 111))],
       note="an empty bucket cannot take shimmer"),
    sc("scoop_stack", [(0, 205, 3), (2, 206, 9999), (4, 206, 7)], basin(11, 13, 10, 11, "w"), frames=[(40, M, (1012, 111))],
       note="result goes to the first non-full stack (slot 4), the full 9999 stack is skipped"),
    sc("threshold_low", [(0, 205, 2)], PIT, {(12, 11): (60, 0), (11, 11): (40, 0), (13, 11): (255, 1)},
       frames=[(20, M, (1012, 111))], note="3x3 water sum 100: refused (lava neighbour not counted)"),
    sc("threshold_high", [(0, 205, 2)], PIT,
       {(12, 11): (60, 0), (11, 11): (41, 0), (13, 10): (200, 0), (13, 11): (255, 1), (11, 10): (30, 1)},
       frames=[(20, M, (1012, 111))], note="sum 301: taken 60, topped up from (11,11) 41 then (13,10) 154 of 200"),
    sc("pickup_lava_mixed", [(0, 205, 2)], PIT,
       {(12, 11): (90, 1), (11, 11): (30, 1), (13, 11): (255, 0), (12, 10): (120, 1)},
       frames=[(20, M, (1012, 111))], note="lava target, water neighbour ignored, partial top-up"),
    sc("pour_water", [(0, 206, 3)], PIT, frames=[(40, M, (1012, 111))]),
    sc("pour_lava", [(0, 207, 3)], PIT, frames=[(40, M, (1012, 111))]),
    sc("pour_honey", [(0, 1128, 3)], PIT, frames=[(40, M, (1012, 111))]),
    sc("pour_partial", [(0, 206, 2)], PIT, {(12, 11): (150, 0), (11, 11): (220, 0), (13, 11): (100, 1)},
       frames=[(12, M, (1012, 111)), (6, (), None), (12, M, (1011, 111)), (6, (), None), (12, M, (1013, 111))],
       note="150 water: pour; 220 water: refused (>=200); 100 lava: refused (other liquid)"),
    sc("pour_tiles", [(0, 206, 9)],
       [(11, 9, "="), (12, 9, "g"), (13, 9, "h"), (14, 9, "1"), (5, 9, "=")],
       frames=[(8, M, (1012, 110)), (4, (), None), (8, M, (1011, 109)), (4, (), None), (8, M, (1012, 109)), (4, (), None),
               (8, M, (1013, 109)), (4, (), None), (8, M, (1014, 109)), (4, (), None), (8, M, (1005, 109))],
       note="stone floor refused; platform 19 and grate 546 accept; half brick and slope refused"),
    sc("contact_lava_water", [(0, 207, 1)], basin(11, 11, 10, 11, "w") + basin(12, 13, 10, 11, "."),
       frames=[(40, M, (1013, 111))], note="lava poured beside water: obsidian; then the empty bucket scoops"),
    sc("contact_water_lava", [(0, 206, 1)], basin(11, 11, 10, 11, "L") + basin(12, 13, 10, 11, "."),
       frames=[(40, M, (1013, 111))]),
    sc("contact_honey_lava", [(0, 1128, 1)], basin(11, 11, 10, 11, "L") + basin(12, 13, 10, 11, "."),
       frames=[(40, M, (1013, 111))]),
    sc("contact_honey_water", [(0, 1128, 1)], basin(11, 11, 10, 11, "w") + basin(12, 13, 10, 11, "."),
       frames=[(40, M, (1013, 111))]),
    sc("range", [(0, 206, 9)], basin(5, 5, 10, 13, "."),
       frames=[(8, M, (1014, 109)), (4, (), None), (8, M, (1015, 109)), (4, (), None), (8, M, (1003, 109)), (4, (), None),
               (8, M, (1002, 109)), (4, (), None), (8, M, (1012, 104)), (4, (), None), (8, M, (1012, 103)), (4, (), None),
               (8, M, (1005, 112)), (4, (), None), (8, M, (1005, 113))],
       note="reach edges: x 1014/1015, 1003/1002, y 104/103, 112/113 (an open shaft at x 1005)"),
    sc("mouse_item", [], basin(11, 13, 10, 11, "w"), mouse=(205, 1), frames=[(30, M, (1012, 111))],
       note="bucket on the cursor (selectedItem 58): the water bucket replaces it on the cursor"),
    sc("mouse_stack", [(0, 206, 9999)], basin(11, 13, 10, 11, "w"), mouse=(205, 3), frames=[(40, M, (1012, 111))],
       note="cursor stack not air, no open stack: GetItem stores the water bucket"),
    sc("ground_drop", [(0, 205, 4)] + DIRT_FULL, basin(11, 13, 10, 11, "w"), frames=[(30, M, (1012, 111))],
       note="full inventory, held stack never air: each water bucket is dropped at the player (two velocity draws);"
            " the inventory stays full so world-item pickup does not interfere"),
    sc("mouse_right", [(0, 205, 2)], basin(11, 13, 10, 11, "w"), frames=[(20, R, (1012, 111))],
       note="right button: no use"),
    sc("hold_release", [(0, 206, 6)], basin(1, 22, 9, 9, "."),
       frames=[(3, M, (1012, 109)), (4, (), None), (1, M, (1011, 109)), (10, (), None), (20, M, (1013, 109)),
               (1, (), None), (9, M, (1004, 109))],
       note="taps, release mid-swing, re-press and hold"),
]

SCENARIOS = {s["name"]: s for s in NORMAL}

# Real seed42 terrain, no arena: the player lands during `settle`, ranges and targets use where it lands.
REAL = [
    dict(name="real_meadow_lava", note="lava bucket onto the surface meadow of lava_meadow (short grass 3 on grass 2,"
         " x 2060-2063, y 295), then the empty bucket keeps swinging", stand=2057, floor=295, inv=[(0, 207, 1)],
         settle=40, frames=[(60, M, (2061, 294))]),
    dict(name="real_pond_a", note="pond A (x 2013-2033, y 308-317): (2013, 309) above the shore holds no liquid (refused), then two scoops at (2014, 310)", stand=2009, floor=308,
         inv=[(0, 205, 3)], settle=60, frames=[(40, M, (2013, 309)), (5, (), None), (20, M, (2014, 310))]),
]
SCENARIOS.update({s["name"]: s for s in REAL})
