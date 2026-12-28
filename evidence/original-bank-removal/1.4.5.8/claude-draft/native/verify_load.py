"""Vanilla 1.4.5.8 load check for any .wld (the file is only read).
usage: python3 verify_load.py <world.wld> [x0 y0 x1 y1]
Runs in the private host: Main.Initialize -> WorldFile.GetAllMetadata -> WorldGen.serverLoadWorldCallBack, then prints
WorldGen.loadFailed, WorldFile._versionNumber, world size/spawn, WorldFile.IsValidWorld(path,false) and a cell region."""
import sys, os, json
from savelib import *
path = os.path.abspath(sys.argv[1])
reg = tuple(map(int, sys.argv[2:6])) if len(sys.argv) >= 6 else (2098, 305, 2106, 309)
before = sha(path)
s = SStream(); boot(s, world=path)
statics(s, "loaded")
s.callm("valid", "static", "IsValidWorld", [("str", path), ("bool", False)], ret="bool", static_type="Terraria.IO.WorldFile")
s.dump2("region", *reg)
res, log = run_named("verify_" + os.path.basename(path).replace(".", "_"), s)
assert sha(path) == before, "file changed by load!"
out = {"file": path, "sha256": before}
for tag, v in res:
    if ":" in tag: out[tag.split(":")[1]] = v
    elif tag == "valid": out["IsValidWorld"] = v["ret"]
    elif tag == "region":
        c = cells2(v, *reg)
        out["region"] = {"%d,%d" % k: ("%d%s%s" % (x["type"], "h" if x["half"] else "", "/%d" % x["slope"] if x["slope"] else "") if x["active"] else ".") + ("w%d" % x["wall"] if x["wall"] else "") for k, x in c.items()}
ok = (not out["WorldGen.loadFailed"]) and out["IsValidWorld"] and out["WorldFile._versionNumber"] == 326
print(json.dumps(out, indent=1)); print("VANILLA LOAD", "OK" if ok else "FAILED")
sys.exit(0 if ok else 1)
