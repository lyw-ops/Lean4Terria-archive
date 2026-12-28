"""Scenario fixtures for the pickaxe capture (written to scenarios.json; the Lean replay reads the same records
from native.json). World: 400 x 500 tiles, worldSurface 100, rockLayer 150, UnderworldLayer = 500 - 200 = 300.
Player 20 x 42 at pixel (16*px, 16*py - 42): feet on row py."""
import json, sys
PICKS = {"copper": 3509, "iron": 1, "gold": 3521, "nightmare": 103}  # ItemID constants read from the exe metadata
def player_at(px, py): return [px * 16.0, py * 16.0 - 42.0]
def box(px, py): return [px - 2, py - 5, px + 12, py + 1]
def ph(label, frames, hold, target): return dict(label=label, frames=frames, hold=hold, target=list(target))
def taps(target, n, gap, press=1, label="tap"):
    out = []
    for _ in range(n): out += [ph(label, press, True, target), ph("release", gap, False, target)]
    return out
def scenario(name, pick, px, py, tiles, phases, seed=1234, walls=()):
    floor = [[x, py, 1] for x in range(px - 8, px + 11)]  # stone floor under the player
    return dict(name=name, pick=PICKS[pick], pickName=pick, seed=seed, maxTilesX=400, maxTilesY=500, worldSurface=100.0, rockLayer=150.0,
                playerPosition=player_at(px, py), box=box(px, py), tiles=floor + [list(t) for t in tiles], walls=[list(w) for w in walls], phases=phases)
SMOKE = [scenario("smoke_copper_ore", "copper", 200, 160, [(203, 159, 7)], [ph("aim", 2, False, (203, 159)), ph("hold", 60, True, (203, 159)), ph("release", 10, False, (203, 159))])]
def all_scenarios():
    out, seed = [], 100
    for pick in PICKS:
        def sc(name, px, py, tiles, phases):
            nonlocal seed; seed += 1
            return scenario(pick + "_" + name, pick, px, py, tiles, phases, seed=seed)
        a = (203, 159)
        # legal reach: hold on copper ore until it breaks, keep holding on the empty cell, release
        out.append(sc("reach_hold_copper_ore", 200, 160, [(203, 159, 7)], [ph("aim", 2, False, a), ph("hold", 75, True, a), ph("release", 8, False, a)]))
        # out of reach (x 212) held, then taps in reach on iron ore; finally a tap far again
        out.append(sc("reach_boundary_iron_ore", 200, 160, [(212, 159, 6), (205, 157, 6)],
                      [ph("aim", 2, False, (212, 159)), ph("hold_far", 30, True, (212, 159)), ph("release", 3, False, (212, 159))]
                      + taps((205, 157), 3, 20) + taps((206, 157), 1, 10) + taps((212, 159), 1, 10)))
        # insufficient power: meteorite (50), demonite underground (55), hellstone (65), obsidian (55)
        out.append(sc("power_meteorite_demonite_hellstone", 200, 160, [(203, 159, 37), (204, 159, 22), (205, 159, 58), (203, 158, 56)],
                      [ph("aim", 2, False, a)] + taps(a, 3, 16) + taps((204, 159), 3, 16) + taps((205, 159), 3, 16) + taps((203, 158), 3, 16)))
        # accumulated hits with decay and expiry, alternating two cells (iron ore / gold ore)
        out.append(sc("accumulate_decay_iron_gold", 200, 160, [(203, 159, 6), (204, 159, 8), (204, 158, 9)],
                      [ph("aim", 2, False, a)] + taps(a, 1, 30) + taps((204, 159), 1, 45) + taps(a, 1, 70) + taps((204, 159), 1, 12)
                      + taps(a, 2, 14) + taps((204, 159), 3, 14) + taps((204, 158), 4, 16)))
        # ordinary blocks: stone, dirt, grass (transforms to dirt instead of breaking), tin, silver
        out.append(sc("blocks_stone_dirt_grass_tin", 200, 160, [(203, 159, 1), (204, 159, 0), (205, 159, 2), (203, 158, 166), (204, 158, 9)],
                      [ph("aim", 2, False, a)] + taps(a, 4, 15) + taps((204, 159), 3, 15) + taps((205, 159), 5, 15)
                      + taps((203, 158), 4, 15) + taps((204, 158), 4, 15)))
        # underworld: hellstone breaks into lava 128 for picks with power >= 65; hit until done
        out.append(sc("underworld_hellstone", 200, 340, [(203, 339, 58), (204, 339, 58)],
                      [ph("aim", 2, False, (203, 339)), ph("hold", 50, True, (203, 339)), ph("hold2", 40, True, (204, 339)), ph("release", 5, False, (204, 339))]))
    return out
def goodworld_scenarios():
    """For the Worthy (Main.getGoodWorld): pick damage doubles, so one hit on grass can reach 100 and
    DoesPickTargetTransformOnKill turns it into a 0-damage hit (grass becomes dirt instead of breaking)."""
    out, seed = [], 900
    for pick in PICKS:
        seed += 1
        s = scenario(pick + "_goodworld_grass_ore", pick, 200, 160, [(203, 159, 2), (204, 159, 2), (203, 158, 7)],
                     [ph("aim", 2, False, (203, 159))] + taps((203, 159), 3, 20) + taps((204, 159), 2, 20) + taps((203, 158), 3, 20), seed=seed)
        s["getGoodWorld"] = True
        out.append(s)
    return out
ALL = all_scenarios()
GOODWORLD = goodworld_scenarios()
if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    out = SMOKE if which == "smoke" else GOODWORLD if which == "goodworld" else ALL
    json.dump(out, open(sys.argv[2] if len(sys.argv) > 2 else "scenarios.json", "w"), indent=1)
