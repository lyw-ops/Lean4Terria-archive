#!/usr/bin/env python3
"""One exploratory run of the grid round's private host (client asset state): the statics and per-type sets the gore
transcription reads for 151 / 152 / 153.  usage: gore_explore.py -> ../work/explore.json"""
import sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__))
GORE = os.path.normpath(os.path.join(HERE, ".."))
GRID = os.path.normpath(os.path.join(GORE, "..", "original-forest-guide-grid", "1.4.5.8"))
GRID_PROBE = os.path.join(GRID, "probe")
sys.path.insert(0, os.path.join(GRID, "catalog-production", "probe")); sys.path.insert(0, GRID_PROBE); os.chdir(GRID_PROBE)
import cp_order  # noqa: F401
from gg_capture import *  # noqa: E402,F401,F403

def cleanup(world, name):
    import shutil
    if os.path.exists(world): os.remove(world)
    for f in (name + ".cmd.bin", name + ".res.bin"):
        if os.path.exists(f): os.remove(f)
    shutil.rmtree(name + ".save", ignore_errors=True)

def main():
    s, world = setup("cpgorex")
    P = os.environ.get("PART", "abcd")
    for t, f, k in (("Terraria.Main", "netMode", "i32"), ("Terraria.Main", "gamePaused", "bool"),
                    ("Terraria.Gore", "goreTime", "i32"), ("Terraria.Main", "gfxQuality", "f32"),
                    ("Terraria.GameContent.ChildSafety", "Disabled", "bool"), ("Terraria.Main", "gameMenu", "bool"),
                    ("Terraria.WorldGen", "isGeneratingOrLoadingWorld", "bool"), ("Terraria.Main", "maxTilesX", "i32"),
                    ("Terraria.Main", "maxTilesY", "i32"), ("Terraria.Main", "screenWidth", "i32"),
                    ("Terraria.Main", "screenHeight", "i32")):
        if "a" in P: s.gets("st." + f, t, f, k)
    if "b" in P: sf2reg(s, "Terraria.Lighting", "_activeEngine"); s.callm2("engine", "reg", "ToString", [], ret="str")
    for t in (151, 152, 153) if "c" in P else ():
        sf2reg(s, "Terraria.Main", "instance"); callreg(s, "loadGore", "LoadGore", [("i32", t)])
        for arr, kind in (("DisappearSpeed", "i32"), ("DisappearSpeedAlpha", "i32"), ("SpecialAI", "i32"), ("IsDrip", "bool")):
            sf2reg(s, "Terraria.ID.GoreID+Sets", arr); regidx(s, t); regval(s, "%s.%d" % (arr, t), kind)
        callstatic_aq(s, "danger.%d" % t, "Terraria.GameContent.ChildSafety, TerrariaServer", "DangerousGore", [("i32", t)], ret="bool")
        sf2reg(s, "Terraria.GameContent.TextureAssets", "Gore"); regidx(s, t); callreg(s, "vw.%d" % t, "get_Value", [], ret="reg"); callreg(s, "w.%d" % t, "get_Width", [], ret="reg"); toint(s, "wi.%d" % t)
        sf2reg(s, "Terraria.GameContent.TextureAssets", "Gore"); regidx(s, t); callreg(s, "vh.%d" % t, "get_Value", [], ret="reg"); callreg(s, "h.%d" % t, "get_Height", [], ret="reg"); toint(s, "hi.%d" % t)
    if "d" in P: sf2reg(s, "Terraria.Main", "gore"); regidx(s, 0); regf(s, "sticky"); regval(s, "g0.sticky", "bool")
    if "d" in P: sf2reg(s, "Terraria.Main", "gore"); regidx(s, 0); regf(s, "timeLeft"); regval(s, "g0.timeLeft", "i32")
    try: res, log = run_named("cpgorex", s)
    finally: cleanup(world, "cpgorex")
    out = {}
    for t, v in res:
        out[t] = v["ret"] if isinstance(v, dict) and "ret" in v else v
    prefixes = ("st.", "Disappear", "SpecialAI", "IsDrip", "danger.", "wi.", "hi.", "g0.")
    summary = {k:v for k,v in out.items() if k.startswith(prefixes) or k == "engine"}
    json.dump(summary, open(os.path.join(GORE, "work", "explore-" + P + ".json"), "w"), indent=1, default=str)
    print(json.dumps(summary, default=str))

main()
