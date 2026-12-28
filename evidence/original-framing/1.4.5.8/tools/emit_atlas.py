"""Compress the original atlas coordinates. Output is numeric atlas data."""
import json
import sys
import textwrap
from pathlib import Path

native = json.loads(Path(sys.argv[1]).read_text())
leaves, branches, roots = {}, {}, {}

def classify(frames, depth, width):
    if depth == 8:
        key = tuple(tuple(p) for p in frames)
        return -1 - leaves.setdefault(key, len(leaves))
    length = len(frames) // width
    keys = [classify(frames[i*length:(i+1)*length],depth+1,width) for i in range(width)]
    if len(set(keys)) == 1:
        return keys[0]
    if width == 2:
        keys.extend([keys[-1], keys[-1]])
    key = (depth, *keys)
    return branches.setdefault(key, len(branches))

for tile, data in native.items():
    roots[int(tile)] = classify(data["frames"], 0, len(data["palette"]))

def lines(rows, wrap=117):
    return "\n".join(textwrap.wrap(", ".join(rows), width=wrap, initial_indent="  ", subsequent_indent="    "))

out = [
"namespace Lean4Terria.OriginalGroundAtlas",
"",
"/-! Sprite atlas coordinates for flat ordinary ground from Terraria 1.4.5.8.",
"Each leaf stores the three possible frame-number variants. Each branch",
"chooses an input neighbor and one of its material categories. Shared",
"branches keep the atlas compact without changing any frame coordinates. -/",
"",
"private def atlas : Array (Array (Nat × Nat)) := #[",
lines(["#[" + ", ".join(f"({x}, {y})" for x,y in k) + "]" for k in leaves]),
"]",
"",
"set_option maxHeartbeats 3000000 in",

"private def branches : Array (Nat × Int × Int × Int × Int) := #[",
lines(["(" + ", ".join(map(str,k)) + ")" for k in branches]),
"]",
"",
"private def root : UInt16 → Option Int",
]
out.extend(f"  | {tid} => some {i}" for tid,i in roots.items())
out.extend([
"  | _ => none",
"",
"/-- The neighbors are top, bottom, left, right, bottom left, bottom right,",
"top left, and top right. The original mixed atlas for dirt, stone, and",
"grass distinguishes those three materials. The other atlases are sampled",
"for matching material against empty cells. -/",
"def frame (center : UInt16) (neighbors : Array (Option UInt16)) (variation : Nat) : Option (Nat × Nat) := do",
"  let mut node ← root center",
"  for _ in [:8] do",
"    if node < 0 then break",
"    let (offset, empty, dirt, stone, grass) ← branches[node.toNat]?",
"    let neighbor : UInt16 := (neighbors[offset]?.getD none).getD 65535",
"    node := if center ≤ 2 then",
"      match neighbor with",
"      | 0 => dirt",
"      | 1 => stone",
"      | 2 => grass",
"      | _ => empty",
"    else if neighbor == center then dirt else empty",
"  if node ≥ 0 then none",
"  else atlas[(-node - 1).toNat]?.bind (·[variation % 3]?)",
"",
"end Lean4Terria.OriginalGroundAtlas",
""])
Path(sys.argv[2]).write_text("\n".join(out))
print(f"{len(leaves)} frame families, {len(branches)} branches")
