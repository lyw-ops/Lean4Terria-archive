#!/usr/bin/env python3
"""../traces/*.json (vanilla LiquidRenderer caches) -> <Out>.lean using RenderCore.lean.  usage: gen_replay.py <Out> <scene> ..."""
import json, os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TR = os.path.join(HERE, "..", "traces")
def lb(b): return "true" if b else "false"
def b01(b): return "1" if b else "0"
def fb(x): return "%08x" % struct.unpack("<I", struct.pack("<f", x))[0]
def cell_line(c):
    return " ".join([fb(c["LiquidLevel"]), fb(c["VisibleLiquidLevel"]), fb(c["Opacity"]), b01(c["IsSolid"]), b01(c["IsHalfBrick"]), b01(c["HasLiquid"]),
        b01(c["HasVisibleLiquid"]), b01(c["HasWall"]), b01(c["HasLeftEdge"]), b01(c["HasRightEdge"]), b01(c["HasTopEdge"]), b01(c["HasBottomEdge"]),
        fb(c["LeftWall"]), fb(c["RightWall"]), fb(c["TopWall"]), fb(c["BottomWall"]), fb(c["VisibleLeftWall"]), fb(c["VisibleRightWall"]),
        fb(c["VisibleTopWall"]), fb(c["VisibleBottomWall"]), str(c["Type"]), str(c["VisibleType"]), str(c["FrameOffset.X"]), str(c["FrameOffset.Y"])])
def draw_line(d):
    return " ".join([b01(d["IsVisible"]), fb(d["Opacity"]), str(d["Type"]), b01(d["IsSurfaceLiquid"]), b01(d["HasWall"]),
        str(d["SourceRectangle.X"]), str(d["SourceRectangle.Y"]), str(d["SourceRectangle.Width"]), str(d["SourceRectangle.Height"]),
        fb(d["LiquidOffset.X"]), fb(d["LiquidOffset.Y"])])
def strs(xs): return "#[" + ", ".join(json.dumps(x) for x in xs) + "]"
def scene(k, name):
    d = json.load(open(os.path.join(TR, name + ".json")))
    x0, y0, w, h = d["box"]
    tiles = ", ".join("(%d, %d, %d, %s, %s, %d)" % (t["x"], t["y"], t.get("type", 0), lb(t.get("active", True)), lb(t.get("halfBrick", False)), t.get("slope", 0)) for t in d["tiles"])
    walls = ", ".join("(%d, %d, %d)" % tuple(wl) for wl in d["wallWrites"])
    liqs = ", ".join("(%d, %d, %d, %d)" % tuple(l) for l in d["liquids"])
    second = ", ".join("(%d, %d, %d, %d)" % tuple(l) for l in d.get("second", []))
    sh = []
    for e in d["shimmerCache"]:
        sh.append("%d %d %s" % (e["X"], e["Y"], draw_line(e)))
        if not e["IsVisible"]: break
    return ("def scene%d : Scene :=\n  { name := %s, box := (%d, %d, %d, %d),\n    tiles := #[%s],\n    walls := #[%s],\n    liquids := #[%s],\n    second := #[%s],\n    cache := %s,\n    draw := %s,\n    shimmer := %s }\n\n"
            % (k, json.dumps(name), x0, y0, w, h, tiles, walls, liqs, second, strs([cell_line(c) for c in d["cache"]]), strs([draw_line(x) for x in d["drawCache"]]), strs(sh)))
out, names = sys.argv[1], sys.argv[2:]
defs = "".join(scene(k, n) for k, n in enumerate(names)) + "def scenes : Array Scene := #[%s]\n\n" % ", ".join("scene%d" % k for k in range(len(names)))
clk = json.load(open(os.path.join(TR, "clock.json")))
defs += "def clockFrames : Array ClockFrame := #[%s]\n" % ", ".join("{ wind := 0x%s, fs := 0x%s, wfs := 0x%s, af := %d, waf := %d }" % (
    f["wind_bits"], f["frameState_bits"], f["waterfallFrameState_bits"], f["_animationFrame"], f["_waterfallAnimationFrame"]) for f in clk["frames"])
open(os.path.join(HERE, out + ".lean"), "w").write(open(os.path.join(HERE, "RenderCore.lean")).read().replace("/-SCENES-/", defs))
print(out, len(names), "scenes")
