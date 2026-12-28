"""Builds cases.ndjson (leafkit probe input) from the six legacy scenario files (capture-map.txt). Each line is one scenario
with its family tag; `worldSurface` (a double, e.g. 146.25) is written as its IEEE-754 bit pattern because the leafkit
host refuses raw floats. usage: python3 gen_cases.py"""
import json, struct, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent
cm = dict(l.split("=") for l in (ROOT / "capture-map.txt").read_text().split())
files = dict(SPAWN="hspawn-scenarios.json", SPAWN2="hspawn2-scenarios.json", UNSPAWN="hunspawn-scenarios.json", SPAWN3="hspawn3-scenarios.json",
             SPAWN4="hspawn4-scenarios.json", SPAWN5="hspawn5-scenarios.json")
order = ["SPAWN", "SPAWN2", "SPAWN3", "SPAWN4", "SPAWN5", "UNSPAWN"]
out, n = [], {}
for k in order:
    cases = json.loads((ROOT / cm[k] / files[k]).read_text())["cases"]
    for c in cases:
        ws = c["world"]["worldSurface"]
        c["world"]["worldSurface"] = struct.unpack("<Q", struct.pack("<d", float(ws)))[0]   # IEEE-754 bits of the double
        c["family"] = k.lower()
        out.append(json.dumps(c, separators=(",", ":"), sort_keys=True))
    n[k] = len(cases)
(ROOT / "cases.ndjson").write_text("\n".join(out) + "\n")
print(n, len(out))
