"""Retain the vertex colors from original TileBatch traces in the desktop comparison."""
import json
import subprocess
from pathlib import Path
here = Path(__file__).resolve().parent
base = here.parent
replay = base / "replay"
got = here / "colors"
got.mkdir(exist_ok=True)
source = (replay / "Replay.lean").read_text()
source = source.replace("import Lean4Terria.OriginalWaterfallDraw", "import Lean4Terria.OriginalDesktopWaterfall")
old = """      let cols := match s.colors with
        | .uniform c => " ".intercalate [hex8 c, hex8 c, hex8 c, hex8 c]
        | _ => "shimmer" """
old = old.rstrip()
new = """      let c := OriginalDesktopWaterfall.spriteColors 0 s
      let cols := " ".intercalate ([c.topLeft, c.topRight, c.bottomLeft, c.bottomRight].map hex8)"""
assert old in source
src = here / "ColorReplay.lean"
src.write_text(source.replace(old, new))
traces = []
for p in sorted((base / "traces").glob("*.json")):
    d = json.loads(p.read_text())
    if "batches" in d and p.stem != "stage1":
        traces.append((p.stem, d["batches"]))
subprocess.run(["lake", "env", "lean", "--run", str(src), str(got),
                *(str(replay / "in" / (name + ".txt")) for name, _ in traces)], check=True)
keys = ("TopLeftColor", "TopRightColor", "BottomLeftColor", "BottomRightColor")
total = 0
shimmer = 0
failures = []
for name, batches in traces:
    actual = {}
    for line in (got / (name + ".txt")).read_text().splitlines():
        words = line.split()
        if words[0] == "spr":
            actual[int(words[1]), int(words[2])] = words[-4:]
    assert len(actual) == sum(len(batch["sprites"]) for batch in batches)
    for b, batch in enumerate(batches):
        for n, sprite in enumerate(batch["sprites"]):
            # Original XNA packs R in the low byte, desktop packs it in the high byte.
            expected = [bytes.fromhex(sprite[key])[::-1].hex() for key in keys]
            got_colors = actual[b, n]
            total += 4
            if batch["texture"] == 25:
                shimmer += 4
            if got_colors != expected:
                failures.append((name, b, n, batch["texture"], expected, got_colors))
if failures:
    print(*failures[:12], sep="\n")
    raise SystemExit(f"{len(failures)} waterfall sprites with differing vertex colors")
print(f"{total}/{total} native desktop vertex colors across {len(traces)} scenes, including {shimmer} shimmer corners")
