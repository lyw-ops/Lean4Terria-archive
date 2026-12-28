"""Read the actual desktop fixture via the original loader and WaterfallManager."""
import os
import sys
from pathlib import Path
here = Path(__file__).resolve().parent
p = Path(sys.argv[1]).resolve(strict=True)
expected = Path(sys.argv[2]).resolve(strict=True)
probe = here.parent / "probe"
sys.path.insert(0, str(probe / "tools"))
from wld_probe import R, parse_file_header, parse_world_header
r = R(p.read_bytes())
parse_file_header(r)
h, _ = parse_world_header(r)
x, y = h["spawnTileX"], h["spawnTileY"]
sys.path.insert(0, str(probe))
os.chdir(probe)
from wflib import CStream, setup_native, new_manager, camera, find, read_sources, run_named

def sample(n):
    s = CStream()
    setup_native(s, [], world=str(p))
    s.gets("failed", "Terraria.WorldGen", "loadFailed", "bool")
    camera(s, x * 16 - 552, y * 16 - 373, 1120, 704, 1)
    new_manager(s)
    find(s)
    read_sources(s, "sources", n)
    rows, _ = run_named("wf_desktop_" + p.stem, s)
    result = dict(rows)
    assert not result["failed"]
    return result

n = sample(0)["sources.currentMax"]
final = sample(n)
got = []
for i in range(n):
    row = tuple(final[f"sources.w{i}.{k}"] for k in ("x", "y", "type"))
    if x - 34 <= row[0] < x + 34 and y - 17 <= row[1] < y:
        line = "source " + " ".join(map(str, row))
        got.append(line)
        print(line)
want = [s for s in expected.read_text().splitlines() if s.startswith("source ")]
assert got == want, (got, want)
print(f"Original Terraria loaded the world and matched {len(want)}/{len(want)} visible fixture sources.")
