from collections import Counter
from capture_opening import SEED42_SHA, parse_world
from safeio import WORLD,regular,sha,exclusive
def world_copy(run):
    original = regular(WORLD).read_bytes()
    assert sha(WORLD) == SEED42_SHA
    fmt, h, offsets = parse_world(original)
    assert fmt["version"] == 326 and h["seedText"] == "42" and h["gameMode"] == 0
    assert not h["hardMode"] and not h["downedBoss3"]
    data = bytearray(original)
    data[offsets["downedBoss3"]] = 1
    assert parse_world(data)[1] == dict(h, downedBoss3=True)
    destination = run / "dungeon.wld"
    exclusive(destination, data)
    return destination, h


def spawn_events(log, natural):
    lines = iter(log.splitlines())
    tick = 0
    pending = None
    spawns, attempts, births = {}, Counter(), {}
    birth = None
    for line in lines:
        if line == ("-440000" if natural else "-420100"):
            assert pending is None and birth is None
            tick += 1
        elif line == "-440001":
            offset, result = (int(next(lines)) for _ in range(2))
            attempts[f"IL_{offset:04x}={result}"] += 1
        elif line == "-440002":
            assert pending is None
            pending = [int(next(lines)) for _ in range(4)]
        elif line == "-440003":
            assert pending is not None
            slot = int(next(lines))
            spawns.setdefault(tick, []).append(dict(x=pending[0], y=pending[1], netId=pending[2], slot=slot))
            pending = None
        elif line == "-440004":
            assert birth is None
            birth = int(next(lines)), int(next(lines))
        elif line == "-440005":
            assert birth is not None
            slot = int(next(lines))
            births.setdefault(tick, []).append(dict(x=birth[0], y=birth[1], slot=slot))
            birth = None
    return spawns, dict(attempts), births


