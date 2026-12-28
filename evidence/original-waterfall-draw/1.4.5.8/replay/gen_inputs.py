#!/usr/bin/env python3
"""traces/<scene>.json -> in/<scene>.txt (replay input) and exp/<scene>.txt (vanilla outputs as canonical lines).
Canonical lines (floats as 8 hex digits of their bits):
  pre i findWaterfallCount currentMax | src i x y type | dist waterfallDist qualityMax | stop i stopAtStep
  batch b layerStack textureId texture nsprites
  spr b j srcX srcY srcW srcH dstX dstY dstW dstH originX originY rotation effects colors(TL TR BL BR | shimmer)
  light i x y r g b | amb wx wy ws lx ly ls | clock k f0..f11
Shimmer sprite colours (texture 25) come from GetCornerColors + SetShimmerVertexColors, which the module leaves to
the caller: both sides print 'shimmer' there, and gen_inputs counts them apart."""
import json, os, struct, sys, glob
HERE = os.path.dirname(os.path.abspath(__file__)); TR = os.path.join(HERE, "..", "traces")
os.makedirs(os.path.join(HERE, "in"), exist_ok=True); os.makedirs(os.path.join(HERE, "exp"), exist_ok=True)
def fb(x): return "%08x" % struct.unpack("<I", struct.pack("<f", x))[0]
FR = ["wFallFrCounter", "regularFrame", "wFallFrCounter2", "slowFrame", "rainFrameCounter", "rainFrameForeground",
      "rainFrameBackground", "lavaRainFrameCounter", "lavaRainFrameForeground", "lavaRainFrameBackground", "snowFrameCounter",
      "snowFrameForeground"]
names = sys.argv[1:] or sorted(os.path.basename(p)[:-5] for p in glob.glob(os.path.join(TR, "*.json")) if not p.endswith("stage1.json"))
shimmer_sprites = 0
for n in names:
    d = json.load(open(os.path.join(TR, n + ".json")))
    inp, exp = [], []
    if d["format"].startswith("lean4terria-waterfall-clock"):
        st = d["start"]
        inp.append("clock %d %s" % (len(d["frames"]), " ".join(str(st.get(f, 0)) for f in FR)))
        for k, fr in enumerate(d["frames"]): exp.append("clock %d %s" % (k, " ".join(map(str, fr))))
    else:
        g, sp = d["globals"], d["spec"]
        inp.append("world %d %d" % (g["maxTilesX"], g["maxTilesY"]))
        inp.append("camera %s %s %d %d" % (fb(g["screenPosition"][0]), fb(g["screenPosition"][1]), g["screenWidth"], g["screenHeight"]))
        inp.append("env %s %r %d %d %d %d" % (fb(g["gfxQuality"]), g["worldSurface"], g["DiscoR"], g["DiscoG"], g["DiscoB"], g["mouseTextColor"]))
        inp.append("manager %d %d %d %d" % (sp.get("maxWaterfallCount", 1000), sp.get("findCount", 0), sp.get("unforced", 0), 1 if sp.get("forced", True) else 0))
        fr = sp.get("frames") or {}
        inp.append("frames " + " ".join(str(fr.get(f, 0)) for f in FR))
        al = sp.get("liquidAlpha", [1.0] + [0.0] * 14)
        inp.append("alpha " + " ".join(fb(a) for a in al))
        inp.append("draws %d" % sp.get("draws", 1))
        for k in ("tileSolid", "tileSolidTop", "Platforms", "BWDBS"):
            inp.append("rule %s %s" % (k, " ".join(map(str, d["rules"][k]))))
        for c in d["cells"]: inp.append("cell " + " ".join(map(str, c)))
        for x, y, r, gg, b in d["light"]: inp.append("light %d %d %d" % (x, y, r | (gg << 8) | (b << 16) | (255 << 24)))
        for i, (fc, cm) in enumerate(d["pre"]): exp.append("pre %d %d %d" % (i, fc, cm))
        for i, s in enumerate(d["sources"]): exp.append("src %d %d %d %d" % (i, s["x"], s["y"], s["type"]))
        exp.append("dist %d %d" % (d["waterfallDist"], d["qualityMax"]))
        for i, v in enumerate(d["stopAfter"]): exp.append("stop %d %d" % (i, v))
        for b, bb in enumerate(d["batches"]):
            exp.append("batch %d %d %d %d %d" % (b, bb["LayerStack"], bb["Texture"], bb["texture"], len(bb["sprites"])))
            for j, s in enumerate(bb["sprites"]):
                cols = "shimmer" if bb["texture"] == 25 else " ".join(s[c] for c in ("TopLeftColor", "TopRightColor", "BottomLeftColor", "BottomRightColor"))
                if bb["texture"] == 25: shimmer_sprites += 1
                exp.append("spr %d %d %s %s %s %s %s %s %s %s %s %s %s %d %s" % (b, j, s["SourceX"], s["SourceY"], s["SourceZ"], s["SourceW"],
                           s["DestinationX"], s["DestinationY"], s["DestinationZ"], s["DestinationW"], s["OriginX"], s["OriginY"],
                           s["Rotation"], s["Effects"], cols))
        for i, l in enumerate(d["lights"]): exp.append("light %d %d %d %s %s %s" % (i, l["x"], l["y"], l["r"], l["g"], l["b"]))
        a = d["ambient"]
        exp.append("amb " + " ".join(a[k] for k in ("ambientWaterfallX", "ambientWaterfallY", "ambientWaterfallStrength",
                                                    "ambientLavafallX", "ambientLavafallY", "ambientLavafallStrength")))
    open(os.path.join(HERE, "in", n + ".txt"), "w").write("\n".join(inp) + "\n")
    open(os.path.join(HERE, "exp", n + ".txt"), "w").write("\n".join(exp) + "\n")
print("scenes %d, shimmer sprites (colours excluded) %d" % (len(names), shimmer_sprites))
