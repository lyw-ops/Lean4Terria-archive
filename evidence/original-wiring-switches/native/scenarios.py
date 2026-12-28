"""Wiring fixtures (written to scenarios.json; the Lean replay reads the same records from native.json).
World 200 x 200, worldSurface 60. Tiles: [x, y, type or -1, wires (red 1, blue 2, green 4, yellow 8), actuator, inActive,
frameX, frameY, wall]. Every scenario presses each switch twice. Switches (136) and levers (132) hang on a wall (wall 4)
and sit on stone, away from actuated blocks, so no frame-important tile is re-framed by an actuation."""
import json, sys
STONE, BRICK, LIHZAHRD, CHEST, SWITCH, LEVER, WALL = 1, 38, 226, 21, 136, 132, 4
RED, BLUE, GREEN, YELLOW = 1, 2, 4, 8
def wire(cells, color): return [[x, y, -1, color, 0, 0, 0, 0, 0] for x, y in cells]
def block(x, y, t=STONE, w=0, act=1, off=0): return [x, y, t, w, act, off, 0, 0, 0]
def switch(x, y, w): return [x, y, SWITCH, w, 0, 0, 0, 0, WALL]
def lever(x, y, w):  # 2x2, top-left (x, y); wires on all four cells
    return [[x + dx, y + dy, LEVER, w, 0, 0, 18 * dx, 18 * dy, WALL] for dx in (0, 1) for dy in (0, 1)]
def merge(*groups):
    cells = {}
    for g in groups:
        for t in g:
            k = (t[0], t[1])
            if k in cells:  # combine wires on the same cell, keep the tile definition
                old = cells[k]; old[3] |= t[3]
                if t[2] >= 0: cells[k] = t[:3] + [old[3]] + t[4:]
            else: cells[k] = list(t)
    return [cells[k] for k in sorted(cells)]
def hline(x0, x1, y): return [(x, y) for x in range(x0, x1 + 1)]
def vline(x, y0, y1): return [(x, y) for y in range(y0, y1 + 1)]
def scenario(name, tiles, presses, seed, box=(85, 85, 120, 112), screen=(100 * 16 - 960, 100 * 16 - 540)):
    return dict(name=name, seed=seed, maxTilesX=200, maxTilesY=200, worldSurface=60.0, screenPosition=list(screen),
                box=list(box), tiles=tiles, presses=[list(p) for p in presses])
def floor(): return [block(x, 101, STONE, 0, 0) for x in range(85, 121)]
ALL = []
# 1. single colour: switch at (90,100) on a wall, red wire up and right to a row of actuated stone, one branch down
red = hline(90, 105, 96) + vline(90, 96, 100) + vline(100, 92, 95)
ALL.append(scenario("single_red_row", merge(floor(), wire(red, RED), [switch(90, 100, RED)],
                    [block(x, 96, STONE, RED) for x in range(95, 104)], [block(100, 92, BRICK, RED), block(100, 93, STONE, RED, 1, 1)]),
                    [(90, 100), (90, 100)], 11))
# 2. two colours crossing: red horizontal, blue vertical; the crossing block carries both (toggled twice per press);
#    a green-only block next to the crossing is never reached
red = hline(92, 110, 94) + vline(92, 94, 100)
blue = vline(101, 86, 99) + hline(96, 101, 99) + vline(96, 99, 100)
ALL.append(scenario("crossing_red_blue", merge(floor(), wire(red, RED), wire(blue, BLUE), [switch(92, 100, RED), switch(96, 100, BLUE)],
                    [block(101, 94, STONE, RED | BLUE)], [block(x, 94, STONE, RED) for x in (104, 106, 108)],
                    [block(101, y, BRICK, BLUE) for y in (88, 90)], [block(102, 93, STONE, GREEN)]),
                    [(92, 100), (96, 100), (92, 100), (96, 100)], 12))
# 3. loop with a tail: a red ring (cells reached from two sides), a T-junction and blocks on the ring, plus a 2-wide wire band
ring = hline(95, 112, 88) + hline(95, 112, 95) + vline(95, 88, 95) + vline(112, 88, 95)
tail = vline(103, 95, 100) + hline(98, 103, 100)
band = hline(105, 110, 89)
ALL.append(scenario("red_loop", merge(floor(), wire(ring + tail + band, RED), [switch(98, 100, RED)],
                    [block(x, 88, STONE, RED) for x in range(97, 111, 2)], [block(112, y, BRICK, RED) for y in range(89, 95, 2)],
                    [block(x, 89, STONE, RED) for x in (106, 107)], [block(103, 97, BRICK, RED, 1, 1)]),
                    [(98, 100), (98, 100)], 13))
# 4. lever (2x2, every cell wired) driving yellow and red; refusals: Lihzahrd brick below the surface before Plantera, and a stone
#    block under a chest (CanKillTile false) are visited but not deactivated; an inactive block re-activates
yel = hline(91, 104, 92) + vline(91, 92, 99)
red = hline(92, 100, 97) + vline(92, 97, 99)
chest = [[106 + dx, 90 + dy, CHEST, 0, 0, 0, 18 * dx, 18 * dy, 0] for dx in (0, 1) for dy in (0, 1)]
ALL.append(scenario("lever_skips", merge(floor(), wire(yel, YELLOW), wire(red, RED), lever(91, 99, YELLOW), [[92, 99, LEVER, RED, 0, 0, 18, 0, WALL]],
                    [block(97, 92, STONE, YELLOW), block(99, 92, LIHZAHRD, YELLOW), block(106, 92, STONE, YELLOW), block(104, 92, STONE, YELLOW, 1, 1),
                     block(96, 97, BRICK, RED), block(98, 97, BRICK, RED | YELLOW)], wire(hline(104, 106, 92), YELLOW), chest,
                    [block(x, 93, STONE, 0, 0) for x in range(105, 109)]),
                    [(91, 99), (92, 100), (91, 99)], 14))
# 5. world edge and silence: a lever at the left edge drives all four colours. Red and green share the lever's vertical
#    path; red turns left to x = 0 (cells with x < 2 are never entered), green continues up; blue runs right along y 100
#    through another switch and another lever (both visited, not toggled); yellow goes to the edge. The camera is
#    3000 px away, so the Mech sound is out of range and draws nothing.
FLOOR5 = [block(x, 101, STONE, 0, 0) for x in range(0, 30)]
red = vline(4, 96, 98) + hline(0, 8, 96)
green = vline(4, 89, 98)
blue = hline(6, 20, 100) + vline(20, 92, 100)
yellow = hline(2, 3, 100) + vline(2, 97, 100)
lev = [[4, 99, LEVER, RED | GREEN, 0, 0, 0, 0, WALL], [4, 100, LEVER, YELLOW, 0, 0, 0, 18, WALL],
       [5, 99, LEVER, 0, 0, 0, 18, 0, WALL], [5, 100, LEVER, BLUE, 0, 0, 18, 18, WALL]]
ALL.append(scenario("edge_four_colours_far", merge(FLOOR5, wire(red, RED), wire(green, GREEN), wire(blue, BLUE), wire(yellow, YELLOW), lev,
                    [switch(14, 100, BLUE)], lever(17, 99, BLUE),
                    [block(x, 96, STONE, RED) for x in (1, 2, 3, 6)], [block(4, y, STONE, GREEN) for y in (90, 92)],
                    [block(20, y, BRICK, BLUE) for y in (92, 94)], [block(2, 98, BRICK, YELLOW)],
                    wire(hline(5, 6, 98), GREEN), [block(6, 98, STONE, GREEN)]),
                    [(5, 100), (4, 99)], 15, box=(0, 85, 30, 103), screen=(4 * 16 - 960 + 3000, 100 * 16 - 540)))
# 6. junctions: the switch has wired neighbours on all four sides (start count 4); a horizontal run enters a vertical
#    line from the side (up and down both new: neighbour order); a fully wired 3 x 3 square whose centre (an actuated
#    block) is reachable from four sides (count 3 of a new cell)
down = vline(100, 101, 103)
up = vline(100, 90, 99)
side = hline(101, 105, 97) + vline(105, 93, 100)
left = hline(93, 99, 100)
square = [(x, y) for x in range(90, 93) for y in range(99, 102)]
right = hline(101, 103, 100)
ALL.append(scenario("junctions_square", merge(floor(), wire(down + up + side + left + square + right, RED), [switch(100, 100, RED)],
                    [block(91, 100, STONE, RED)], [block(105, y, BRICK, RED) for y in (93, 95)], [block(100, 90, STONE, RED)],
                    [block(103, 100, BRICK, RED)]),
                    [(100, 100), (100, 100)], 16))
# 7. start cluster: the switch and its upper neighbour (100, 99) both have wired cells on all four sides; the neighbour's
#    count reaches 0, and only the start count 4 keeps the switch from being queued again after its fourth arrival
#    (a Python BFS model confirmed that count 3 changes the visit sequence here before this fixture was captured)
cluster = hline(99, 101, 99) + hline(99, 101, 100) + [(100, 101)] + vline(100, 92, 98) + hline(101, 106, 98)
ALL.append(scenario("start_cluster", merge(floor(), wire(cluster, RED), [switch(100, 100, RED)],
                    [block(100, 92, STONE, RED)], [block(105, 98, BRICK, RED)]), [(100, 100), (100, 100)], 17))
if __name__ == "__main__":
    json.dump(ALL, open(sys.argv[1] if len(sys.argv) > 1 else "scenarios.json", "w"), indent=1)
