#!/usr/bin/env python3
"""../traces/<scenario>.json (vanilla) -> <Out>.lean using ItemCore.lean.  usage: gen_replay.py <Out> <scenario> ..."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TR = os.path.join(HERE, "..", "traces")
def lb(b): return "true" if b else "false"
def obs(d):
    return "(%s, %d, %d, 0x%s, 0x%s, 0x%s, 0x%s, %s, %d, %s, %s, %s, %d)" % (lb(d["active"]), d["type"], d["stack"], *d["position_bits"],
        *d["velocity_bits"], lb(d["wet"]), d["wetCount"], lb(d["lavaWet"]), lb(d["honeyWet"]), lb(d["shimmerWet"]), max(0, d["timeSinceItemSpawned"]))
def scen(k, name):
    d = json.load(open(os.path.join(TR, name + ".json")))
    tiles = ", ".join("(%d, %d, %d, %s)" % (t["x"], t["y"], t["type"], lb(t.get("active", True))) for t in d["tiles"])
    liqs = ", ".join("(%d, %d, %d, %d)" % tuple(l) for l in d["liquids"])
    spawns = ", ".join("(%d, %d, %d, %d, %d, %d)" % tuple(spawn) for spawn in d["spawns"])
    frames = ",\n      ".join("#[%s]" % ", ".join(obs(f["items"][str(i)]) for i in range(len(f["items"]))) for f in d["frames"])
    return ("set_option maxRecDepth 100000 in\ndef scenario%d : Scenario :=\n  { name := %s,\n    tiles := #[%s],\n    liquids := #[%s],\n    spawns := #[%s],\n    frames := #[\n      %s] }\n\n"
            % (k, json.dumps(name), tiles, liqs, spawns, frames))
out, names = sys.argv[1], sys.argv[2:]
defs = "".join(scen(k, n) for k, n in enumerate(names)) + "def scenarios : Array Scenario := #[%s]\n" % ", ".join("scenario%d" % k for k in range(len(names)))
open(os.path.join(HERE, out + ".lean"), "w").write(open(os.path.join(HERE, "ItemCore.lean")).read().replace("/-SCENARIOS-/", defs))
print(out, len(names), "scenarios")
