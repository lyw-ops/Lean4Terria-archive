"""Keep the NPC fields needed by the production opening replay."""
import json
import re
from pathlib import Path

root = Path(__file__).resolve().parent
source = root.parent / "original-forest-critter/1.4.5.8/probe/work/cr_replica.json"
records = json.loads(source.read_text())["flat"]
fields = ("position", "velocity", "direction", "directionY", "spriteDirection",
          "timeLeft", "active", "frame.Y", "wet", "wetCount", "collideX", "collideY",
          "ai0", "ai1", "ai2", "ai3")
rows = [{} for _ in range(148, 534)]
pattern = re.compile(r"^f(\d+)\.N\.b\.(.+)$")
for name, val in records.items():
    m = pattern.match(name)
    if m and m[2] in fields:
        rows[int(m[1])-148][m[2]] = val
for row in rows:
    assert len(row) == len(fields)
    row["frameY"] = row.pop("frame.Y")
    row["ai"] = [row.pop(f"ai{i}") for i in range(4)]
target = root / "bunny-states.json"
temp = target.with_suffix(".tmp")
temp.write_text(json.dumps(rows, separators=(",", ":")) + "\n")
temp.replace(target)
