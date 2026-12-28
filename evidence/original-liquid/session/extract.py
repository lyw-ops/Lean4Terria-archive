from pathlib import Path
import json
import sys

from rec import read

source, target = map(Path, sys.argv[1:])
for name in ("idle", "pond_a_shaft", "pond_b_breach"):
    metadata = json.loads((source / (name + ".vanilla.json")).read_text())
    raw = read(str(source / (name + ".vanilla.liq.gz")))
    loaded = {}
    frames = []
    draws = 0
    for record in raw:
        tag = record["tag"]
        for field, size in (("queue", 4), ("buffer", 2)):
            data = record[field]
            if data is not None:
                record[field] = [data[i:i+size] for i in range(0, len(data), size)]
        if tag in ("raw", "quickwater", "watercheck1", "settle", "watercheck2"):
            for x, y, value in record["cells"]:
                loaded[x, y] = value
            if tag == "watercheck2":
                frames.append(dict(record, draws=0, cells=[[x,y,v] for (x,y),v in sorted(loaded.items())]))
            continue
        if tag != "edits":
            draws += record["draws"]
        frames.append(dict(record, draws=draws))
    (target / (name + ".json")).write_text(json.dumps(dict(digs=metadata["digs"], frames=frames),
                                                        separators=(",", ":")) + "\n")
