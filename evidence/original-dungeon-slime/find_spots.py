"""List standing spots inside the seed-42 dungeon of the read-only fixture world.

A spot (x, y) means the player stands on solid floor tile row y with its feet at
pixel y * 16, the same convention as the capture scripts. The spot needs a 2x3
empty box above the floor and dungeon walls behind most of the surrounding area.
"""
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
root = Path(__file__).resolve().parent
sys.path[:0] = [str(root), str(root.parent / "original-angry-bones/probe/tools")]
from safeio import WORLD, regular
from wld_probe import NO_TILE, R, parse_file_header, parse_tiles, parse_world_header

DUNGEON_WALLS = {7, 8, 9, 94, 95, 96, 97, 98, 99}
BRICKS = {41, 43, 44}


def main():
    data = regular(WORLD).read_bytes()
    r = R(data)
    fh = parse_file_header(r)
    r.p = fh["section_offsets_raw"][0]
    header, _ = parse_world_header(r)
    w, h = header["maxTilesX"], header["maxTilesY"]
    r.p = fh["section_offsets_raw"][1]
    tiles, _ = parse_tiles(r, w, h, fh["frame_important"])

    def at(x, y):
        return x * h + y

    def solid(x, y):
        return tiles.type[at(x, y)] in BRICKS and tiles.brick[at(x, y)] == 0

    def empty(x, y):
        return tiles.type[at(x, y)] == NO_TILE and tiles.liquid[at(x, y)] == 0

    spots = []
    surface = header["worldSurface"]
    for x in range(40, w - 40):
        for y in range(int(surface) + 5, h - 60):
            if not (solid(x, y) and solid(x - 1, y)):
                continue
            if not all(empty(x + dx, y - dy) for dx in (-1, 0) for dy in (1, 2, 3)):
                continue
            walls = sum(tiles.wall[at(x + dx, y + dy)] in DUNGEON_WALLS
                        for dx in range(-20, 21) for dy in range(-15, 6))
            if walls >= 600:
                spots.append((x, y, walls))
    # Thin the list so neighbouring spots on one floor collapse to one entry.
    chosen = []
    for x, y, walls in spots:
        if all(abs(x - cx) > 12 or abs(y - cy) > 6 for cx, cy, _ in chosen):
            chosen.append((x, y, walls))
    json.dump(dict(width=w, height=h, surface=surface, dungeon=[header.get("dungeonX"), header.get("dungeonY")],
                   spots=chosen), sys.stdout)
    print()


if __name__ == "__main__":
    main()
