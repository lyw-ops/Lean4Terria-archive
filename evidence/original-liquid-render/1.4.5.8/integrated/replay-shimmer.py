#!/usr/bin/env python3
"""Compare the Lean packed vertex colors with native colors and FNA packing."""
import json
import struct
import subprocess
from pathlib import Path

here = Path(__file__).resolve().parent
pack_float = lambda x: struct.unpack("<f", struct.pack("<f", x))[0]

def rgba(channels):
    return int.from_bytes(bytes(channels), "big")

samples = json.loads((here / "shimmer-native.json").read_text())
source = here / "ShimmerReplay.lean"
opacities = (1.0, 0.95, 0.75, 0.6, 0.2, 0.01)
with source.open("w") as out:
    print("import Lean4Terria.OriginalLiquidRender", "open Lean4Terria.OriginalLiquidRender",
          "def samples : Array (Float × Bool × Int × Int × Nat × Array (Float32 × UInt32 × UInt32)) := #[",
          sep="\n", file=out)
    for s in samples:
        t, top, x, y, frame = (s[k] for k in ("time", "top", "x", "y", "frame"))
        row = []
        for op in opacities:
            op32 = pack_float(op)
            alpha = int(pack_float(255 * op32))
            norm_alpha = pack_float(alpha / 255)
            base = rgba(int(pack_float(pack_float(c * norm_alpha) * 255)) for c in s["base"])
            glitter = rgba(int(pack_float(c * op32)) for c in s["glitter"])
            row.append(f"({op}, {base}, {glitter})")
        print(f"  ({t}, {str(top).lower()}, {x}, {y}, {frame}, #[{', '.join(row)}]),", file=out)
    print("""] 
def main : IO Unit := do
  let mut frameMatches := 0
  let mut baseMatches := 0
  let mut glitterMatches := 0
  let mut total := 0
  for (t, top, x, y, frame, colors) in samples do
    let actualFrame := shimmerFrame t top x y
    if actualFrame == frame then frameMatches := frameMatches + 1
    else IO.println s!"frame t={t} top={top} ({x},{y}): {actualFrame} vs {frame}"
    for (opacity, base, glitter) in colors do
      let actualBase := shimmerBaseColor t opacity x y
      let actualGlitter := shimmerGlitterColor t opacity top x y
      if actualBase == base then baseMatches := baseMatches + 1
      else IO.println s!"base t={t} ({x},{y}) op={opacity}: {actualBase} vs {base}"
      if actualGlitter == glitter then glitterMatches := glitterMatches + 1
      else IO.println s!"glitter t={t} top={top} ({x},{y}) op={opacity}: {actualGlitter} vs {glitter}"
      total := total + 1
  IO.println s!"shimmer frame {frameMatches}/{samples.size}, base RGBA {baseMatches}/{total}, glitter RGBA {glitterMatches}/{total}"
  unless frameMatches == samples.size && baseMatches == total && glitterMatches == total do
    throw (IO.userError "shimmer comparison failed")
""", file=out)
subprocess.run(["lake", "env", "lean", "--run", str(source)], cwd=here.parents[3], check=True)
