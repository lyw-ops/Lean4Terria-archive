"""Open the desktop F5 copy of the fixture with the original game's world loader."""
import json
import struct
import sys
from collections import Counter
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "probe"))
from plrlib import PlrStream, host_base, run_named

world = Path(sys.argv[1]).resolve()
s = PlrStream()
host_base(s, str(world))
s.gets("failed", "Terraria.WorldGen", "loadFailed", "bool")
s.dump_tiles("four pools", 2074, 307, 2130, 313)
result, _ = run_named("lr_integrated_desktop_" + world.stem, s)
result = dict(result)
assert not result["failed"]
cells = list(struct.iter_unpack("<HBBBBhhH", result["four pools"]))
counts = {}
for start, kind, name in [(2074, 0, "water"), (2088, 2, "honey"), (2107, 1, "lava"), (2121, 3, "shimmer")]:
    pool = [cells[(x - 2074) * 7 + y] for x in range(start, start + 10) for y in range(7)]
    active = [(actual_kind, amount) for _, _, _, amount, actual_kind, _, _, _ in pool if amount]
    assert len(active) >= 40 and all(actual_kind == kind for actual_kind, _ in active), (name, active)
    counts[name] = {"type": kind, "cells": len(active), "amounts": dict(Counter(amount for _, amount in active))}
(here / "desktop-readback.json").write_text(json.dumps(counts, indent=2) + "\n")
print(counts)
