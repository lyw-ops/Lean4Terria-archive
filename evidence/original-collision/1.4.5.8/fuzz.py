import json, random, struct, sys
from pathlib import Path

out = Path(sys.argv[1])
world = Path(sys.argv[2])
rng = random.Random(1458)
stream = bytearray()
for index in (1, 10, 19):
    stream.extend(struct.pack('<BBi?', 5, 0, index, True))
stream.extend(struct.pack('<BBi?', 5, 1, 19, True))

def fbits(number):
    return struct.unpack('<I', struct.pack('<f', number))[0]

cases = []
old = []
for index in range(1500):
    for x, y in old:
        stream.extend(struct.pack('<Bii', 7, x, y))
    for_box = index % 7 == 0
    coords = [(10, 10)] if for_box else rng.sample([(x, y) for x in range(8, 13) for y in range(8, 13)], rng.randrange(1, 12))
    cells = []
    for x, y in coords:
        tile_id = rng.choice([1, 1, 10, 19])
        half, slope = rng.choice([(True, 0), (False, 0), (False, 0), (False, 1), (False, 2), (False, 3), (False, 4)])
        actuated = rng.randrange(6) == 0
        frame_y = rng.choice([0, 0, 18, 900]) if tile_id == 19 else 0
        stream.extend(struct.pack('<BiiH??B?hh', 2, x, y, tile_id, True, half, slope, actuated, 0, frame_y))
        cells.append(dict(x=x, y=y, id=tile_id, half=half, slope=slope, actuated=actuated, frameY=frame_y))
    old = coords
    position = [rng.randint(260, 360) / 2 for _ in range(2)]
    velocity = [rng.randint(-12, 12) / 2 for _ in range(2)]
    width = rng.randint(8, 24)
    height = rng.randint(10, 38)
    fall, fall2, ignore_doors, ignore_aetherium, hoik = [bool(rng.getrandbits(1)) for _ in range(5)]
    gravity = rng.choice([-1, 1])
    is_slope = bool(index & 1)
    stream.append(9)
    if is_slope:
        stream.extend(struct.pack('<B4fiif??', 4, *position, *velocity, width, height, 0.4, fall, ignore_aetherium))
    else:
        stream.extend(struct.pack('<B4fii??i???', 3, *position, *velocity, width, height, fall, fall2,
                                  gravity, ignore_doors, ignore_aetherium, hoik))
    cases.append(dict(cells=cells, position=list(map(fbits, position)), velocity=list(map(fbits, velocity)),
                      width=width, height=height, falling=fall, fall2=fall2, gravity=gravity,
                      ignoreDoors=ignore_doors, ignoreAetherium=ignore_aetherium, hoik=hoik, isSlope=is_slope, walkGravity=None, useWorld=False))
for index in range(500):
    for x, y in old:
        stream.extend(struct.pack('<Bii', 7, x, y))
    coords = [(10, 10)] if index % 3 == 0 else [(9, 10), (10, 10), (11, 10)]
    cells = []
    for x, y in coords:
        tile_id = rng.choice([1, 1, 19])
        slope = rng.choice([1, 1, 2, 2, 3, 4, 0])
        half = slope == 0 and bool(rng.getrandbits(1))
        actuated = rng.randrange(10) == 0
        stream.extend(struct.pack('<BiiH??B?hh', 2, x, y, tile_id, True, half, slope, actuated, 0, 0))
        cells.append(dict(x=x, y=y, id=tile_id, half=half, slope=slope, actuated=actuated, frameY=0))
    old = coords
    width, height = rng.randint(8, 24), rng.randint(10, 38)
    position = [rng.randint(296, 350) / 2, rng.randint(306, 348) / 2 - height]
    gravity = rng.choice([0.4, 0.3, 0.0])
    velocity = [rng.randint(-10, 10) / 2, gravity if index % 5 else -1.0]
    stream.append(9)
    stream.extend(struct.pack('<B4fiif', 10, *position, *velocity, width, height, gravity))
    cases.append(dict(cells=cells, position=list(map(fbits, position)), velocity=list(map(fbits, velocity)),
                      width=width, height=height, falling=False, fall2=False, gravity=1,
                      ignoreDoors=False, ignoreAetherium=False, hoik=False, isSlope=False, walkGravity=fbits(gravity), useWorld=False))
for x, y in old:
    stream.extend(struct.pack('<Bii', 7, x, y))
fixture = json.loads((world / 'seed42-reference.json').read_text())
patch = fixture['patch']
tables = json.loads((world / 'tile_tables_1458.json').read_text())['tables_true_indices']
framed = set(fixture['file_format']['frame_important'])
solid = set(tables['tileSolid'])
solid_top = set(tables['tileSolidTop'])
(out / 'effective-tile-rules.json').write_text(json.dumps(dict(solid=sorted(solid), solidTop=sorted(solid_top))))
x0, y0 = patch['origin_tile']
ids = {v for row in patch['tile_id'] for v in row if v >= 0}
for tile_id in sorted(ids):
    stream.extend(struct.pack('<BBi?', 5, 0, tile_id, tile_id in solid))
    stream.extend(struct.pack('<BBi?', 5, 1, tile_id, tile_id in solid_top))
for dy, row in enumerate(patch['tile_id']):
    for dx, tile_id in enumerate(row):
        if tile_id < 0:
            continue
        shape = patch['brick'][dy][dx]
        frame_x, frame_y = (patch['frame_x'][dy][dx], patch['frame_y'][dy][dx]) if tile_id in framed else (-1, -1)
        inactive = bool(patch['inactive'][dy][dx])
        stream.extend(struct.pack('<BiiH??B?hh', 2, x0+dx, y0+dy, tile_id, True, shape == 1, max(shape-1, 0),
                                  inactive, frame_x, frame_y))
spawn_x, spawn_y = fixture['world']['spawn_tile']
for index in range(300):
    position = [(spawn_x + rng.randint(-17, 17)) * 16 + rng.randrange(32)/2,
                (spawn_y + rng.randint(-8, 9)) * 16 + rng.randrange(32)/2 - 42]
    gravity = 0.4
    velocity = [rng.randrange(-12, 13)/2, gravity if index % 3 == 0 else rng.randrange(-18, 19)/2]
    fall = bool(index & 1)
    stream.append(9)
    if index % 3 == 0:
        stream.extend(struct.pack('<B4fiif', 10, *position, *velocity, 20, 42, gravity))
    elif index % 3 == 1:
        stream.extend(struct.pack('<B4fiif??', 4, *position, *velocity, 20, 42, gravity, fall, False))
    else:
        stream.extend(struct.pack('<B4fii??i???', 3, *position, *velocity, 20, 42, fall, False, 1, False, False, True))
    cases.append(dict(cells=[], position=list(map(fbits, position)), velocity=list(map(fbits, velocity)),
                      width=20, height=42, falling=fall, fall2=False, gravity=1, ignoreDoors=False,
                      ignoreAetherium=False, hoik=True, isSlope=index % 3 == 1,
                      walkGravity=fbits(gravity) if index % 3 == 0 else None, useWorld=True))
stream.append(0)
(out / 'fuzz.in.bin').write_bytes(stream)
(out / 'fuzz-input.json').write_text(json.dumps(cases, separators=(',', ':')))
print(f'{len(cases)} cases; {len(stream)} command bytes')
