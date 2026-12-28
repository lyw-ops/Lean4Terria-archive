#!/usr/bin/env python3
"""../traces/<scenario>.json (vanilla) -> <Out>.lean using WetCore.lean.  usage: gen_replay.py <Out> <scenario> ..."""
import json, os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TR = os.path.join(HERE, "..", "traces")
def lb(b): return "true" if b else "false"
def fb(x): return "0x%08x" % struct.unpack("<I", struct.pack("<f", x))[0]
def scen(k, name):
    d = json.load(open(os.path.join(TR, name + ".json")))
    sx, fl = d["stand"]
    tiles = ", ".join("(%d, %d, %d, %s)" % (t["x"], t["y"], t["type"], lb(t.get("active", True))) for t in d["tiles"])
    liqs = ", ".join("(%d, %d, %d, %d)" % tuple(l) for l in d["liquids"])
    rows = []
    for f in d["frames"]:
        p = f["player"]; keys = set(f["keys"])
        e = "{ px := 0x%s, py := 0x%s, vx := 0x%s, vy := 0x%s, wet := %s, wetCount := %d, jump := %d, gravity := 0x%s, maxFall := 0x%s, jumpHeight := %d, jumpSpeed := 0x%s, direction := %d, releaseJump := %s, gfxOffY := 0x%s }" % (
            *p["position_bits"], *p["velocity_bits"], lb(p["wet"]), p["wetCount"], p["jump"], p["gravity_bits"], p["maxFallSpeed_bits"],
            f["jumpHeight"], f["jumpSpeed_bits"], p["direction"], lb(p["releaseJump"]), p["gfxOffY_bits"])
        e = e.replace("direction := -1", "direction := (-1)").replace("jump := -", "jump := -")
        rows.append("{ left := %s, right := %s, jump := %s, exp := %s }" % (lb("Left" in keys), lb("Right" in keys), lb("Jump" in keys), e))
    return ("set_option maxRecDepth 100000 in\ndef scenario%d : Scenario :=\n  { name := %s, x := %s, y := %s,\n    tiles := #[%s],\n    liquids := #[%s],\n    frames := #[\n      %s] }\n\n"
            % (k, json.dumps(name), "%d" % (sx * 16), "%d" % (fl * 16 - 42), tiles, liqs, ",\n      ".join(rows)))
out, names = sys.argv[1], sys.argv[2:]
defs = "".join(scen(k, n) for k, n in enumerate(names)) + "def scenarios : Array Scenario := #[%s]\n" % ", ".join("scenario%d" % k for k in range(len(names)))
src = open(os.path.join(HERE, "WetCore.lean")).read().replace("/-SCENARIOS-/", defs)
open(os.path.join(HERE, out + ".lean"), "w").write(src); print(out, len(names), "scenarios")
