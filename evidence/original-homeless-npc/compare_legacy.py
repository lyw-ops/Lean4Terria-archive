"""Cross-check: a leafkit corpus (new host: shipped Mono) against the legacy native.json rows (old host: .NET 8) of the same scenarios.
usage: compare_legacy.py CORPUS.ndjson[.gz]  -> prints per-family equal/different counts and the first differences."""
import gzip, json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent
cm = dict(l.split("=") for l in (ROOT / "capture-map.txt").read_text().split())
leg = {k.lower(): json.loads((ROOT / d / "native.json").read_text())["rows"] for k, d in cm.items()}
opener = gzip.open if sys.argv[1].endswith(".gz") else open
idx, res, shown = {}, {}, 0
for l in opener(sys.argv[1], "rt"):
    r = json.loads(l); f = r["in"]["family"]; k = idx.get(f, 0); idx[f] = k + 1
    new = r.get("out"); old = leg[f][k]
    if new is None: res.setdefault(f, [0, 0])[1] += 1; print("THROWS", f, k, r.get("throws")); continue
    diff = {x: (new[x], old.get(x)) for x in new if x in old and new[x] != old[x] and not (x == "failure" and new[x] and old[x] and old[x].startswith(new[x]))}
    res.setdefault(f, [0, 0])[0 if not diff else 1] += 1
    if diff and shown < 4: shown += 1; print(f, k, json.dumps(diff)[:600])
print(res)
