"""Stage 2 of the house families: for every town-pet / pet-newcomer case in which QuickFindHome gave the newcomer a home (native result of
the capture hspawn-l_33i38r), the same world again with an Old Man (type 37, homed, not a donor) standing on exactly that home tile. A pet newcomer can share
the room with a category-0 NPC, so the 'IsRoomConsideredOccupiedForNPCIndex' compare of the two housing categories is reached."""
import json, struct
from pathlib import Path
ROOT = Path(__file__).resolve().parent
CAP = ROOT / "hspawn-l_33i38r"
def bits(x): return struct.unpack("<I", struct.pack("<f", x))[0]
def f32(x): return struct.unpack("<f", struct.pack("<f", x))[0]
d = json.loads((CAP / "hspawn4-scenarios.json").read_text()); nat = json.loads((CAP / "native.json").read_text())["rows"]
out = []
for k, c, n in zip(d["kinds"], d["cases"], nat):
    b = n["birth"]
    if k not in ("prioPet", "pet") or not b or b["homeless"]: continue
    c = json.loads(json.dumps(c)); x, y = b["homeX"], b["homeY"]
    c["npcs"].append([37, True, False, x, y, bits(f32(x * 16 + 10)), bits(f32(y * 16 + 20)), -1, -1, True, False])
    out.append(c)
(ROOT / "hspawn5-scenarios.json").write_text(json.dumps(dict(cases=out), separators=(",", ":")))
print(len(out))
