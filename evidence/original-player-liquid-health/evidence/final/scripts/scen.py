"""Breath / drowning / lava scenarios on the sky shelf (arena.py: ORIGIN (1000, 100), floor row 10 = y 110,
player body x 1008..1009, y 107..109).  Liquids are written with SETLIQ (not queued), so they stay where they are."""
from arena import shelf, basin, ORIGIN, FLOOR, STAND
R, L = ("Right",), ("Left",)


def walls(*cols): return [(c, r, "#") for c in cols for r in range(2, 10)]
def pool(ch): return walls(5, 12) + basin(6, 11, 2, 9, ch)            # closed pool, liquid rows 2..9 (y 102..109)
def block_right(ch): return walls(5) + basin(6, 11, 2, 9, ch)          # open to the right: walk out
def sc(name, features, frames, note="", set=(), amounts=None):
    return dict(name=name, note=note, stand=STAND, floor=FLOOR, settle=0, set=list(set),
                arena=dict(origin=ORIGIN, map=shelf(features=features), amounts=amounts or {}), frames=frames)

BIG = [("statLifeMax", "i32", 400), ("statLife", "i32", 400)]
S = [
    sc("water_drown_full", pool("w"), [(1780, ())], "submerged from frame 1, no input: breath 200 -> 0, -2 life per 7 frames, drowning death, dead frames"),
    sc("water_recover", block_right("w"), [(300, ()), (60, R), (150, ()), (60, L), (100, ())],
       "300 frames under water, walk out to the right, recover (+3 per frame), walk back in"),
    sc("water_death_quick", pool("w"), [(100, ())], "breath 1, life 5 at start: the drowning ticks and the death boundary, dead frames",
       set=[("breath", "i32", 1), ("statLife", "i32", 5)]),
    sc("honey_drown", pool("H"), [(600, ())], "honey: Honey buff (+2 regen), drowning in honey, death", set=[("breath", "i32", 20)]),
    sc("honey_recover", block_right("H"), [(200, ()), (110, R), (300, ())], "honey, walk out, recovery while the Honey buff runs down"),
    sc("wet_head_dry", basin(6, 11, 8, 9, "w") + walls(5, 12), [(200, ())], "liquid rows 8..9 only: wet body, head out: no breath loss"),
    sc("head_liquid_1", walls(5, 12) + basin(6, 11, 8, 9, "w") + basin(6, 11, 7, 7, "."), [(40, ())],
       "rows 8..9 full, row 7 (head row) liquid 1: DrownCollision boundary", amounts={(c, 7): (1, 0) for c in range(6, 12)}),
    sc("lava_stand", pool("L"), [(80, ())], "in lava from frame 1 (lavaMax 0): 80 damage, cooldown 40, On Fire!, second hit kills"),
    sc("lava_walk_400", basin(11, 13, 7, 9, "L"), [(75, R), (500, ())],
       "statLifeMax 400: walk right through a 3-wide lava strip (about 40 frames: the cooldown runs out inside, two hits), then stand: On Fire! for 420 frames, regen after", set=BIG),
    sc("lava_burn_death", basin(12, 12, 7, 9, "L"), [(60, R), (300, ())],
       "life 90: one lava column, one hit (10 left), then On Fire! burns to death (UpdateLifeRegen -> KillMe)",
       set=[("statLife", "i32", 90)]),
    sc("lava_then_water", basin(11, 12, 7, 9, "L") + basin(13, 18, 7, 9, "w"), [(60, R), (100, ())],
       "lava then water: the water removes On Fire!", set=BIG),
]
S.append(sc("dry_control", [], [(700, ())], "no liquid: the draws of the rest of Player.Update (3 per frame, a 5-draw event at t254)"))
SCENARIOS = {s["name"]: s for s in S}
