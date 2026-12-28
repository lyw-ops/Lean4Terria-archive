#!/usr/bin/env python3
"""traces/<group>.json -> replay/input.txt for Replay.lean. Only the inputs go to Lean: world statics, the dumped box
(non-empty cells as vanilla held them after the fixture writes), backgrounds, treeX, the initial bg state and per frame
the player position, Main.Camera (the pair GetAreaToLight uses: Scaled* when Lighting.UsingNewLighting, else
Unscaled*), Main.screenPosition.X, screenWidth, bloodMoon, dayTime. Every vanilla output stays in the trace."""
import json, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TR = os.path.join(HERE, "..", "traces")
GROUPS = ["thresholds", "fountains", "transitions", "extras"]
BG = ["treeBG1", "treeBG2", "treeBG3", "treeBG4", "corruptBG", "crimsonBG", "hallowBG", "desertBG", "jungleBG", "oceanBG", "snowBG", "mushroomBG"]
def f32(x): return struct.unpack("<I", struct.pack("<f", x))[0]
def f64(x): return struct.unpack("<Q", struct.pack("<d", x))[0]
def main(out="input.txt"):
    L = []
    for g in GROUPS:
        d = json.load(open(os.path.join(TR, g + ".json"))); w = d["world"]
        for sc in d["scenarios"]:
            fl = sc["flags"]
            L.append("SCEN %s/%s" % (g, sc["name"]))
            L.append("WORLD %d %d %d %d %d %d %d" % (w["maxTilesX"], w["maxTilesY"], f64(w["worldSurface"]), f64(w["rockLayer"]),
                                                    fl["remixWorld"], fl["infectedSeed"], fl["lowTiles"]))
            L.append("BGS " + " ".join(str(sc["backgrounds"][k]) for k in BG))
            L.append("TREEX " + " ".join(str(v) for v in w["treeX"][:3]))
            L.append("BOX %d %d %d %d" % tuple(sc["box"]))
            L.append("CELLS %d" % len(sc["cells"]))
            L += [" ".join(str(v) for v in c) for c in sc["cells"]]
            L.append("BG0 %d %d %d" % tuple(sc["bg0"]))
            for fr, nat in zip(sc["frames"], sc["native"]):
                cam = ("Scaled" if nat["newLighting"] else "Unscaled")
                pos, size = nat[cam + "Position_bits"], nat[cam + "Size_bits"]
                L.append("FRAME %d %d %d %d %d %d %d %d %d %d" % (f32(fr[0] - 10.0), f32(fr[1] - 21.0), pos[0], pos[1], size[0], size[1],
                                                               f32(fr[2]), sc["screen"][0], fl["bloodMoon"], fl["dayTime"]))
            L.append("END")
    open(os.path.join(HERE, out), "w").write("\n".join(L) + "\n")
    print("wrote", out, len(L), "lines")
if __name__ == "__main__": main(*sys.argv[1:])
