"""Observe original NewGore/Update on private client assets, with a declared dry arena."""
import json, os, struct, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
GORE = HERE.parent
GRID = GORE.parent / "original-forest-guide-grid/1.4.5.8"
PROBE = GRID / "probe"
sys.path.insert(0, str(GRID / "catalog-production/probe"))
sys.path.insert(0, str(PROBE))
os.chdir(PROBE)
import cp_order
from gg_capture import *
from private_binary import steam_check

FIELDS = {"type":"i32", "active":"bool", "alpha":"i32", "rotation":"f32", "scale":"f32",
          "timeLeft":"i32", "sticky":"bool", "behindTiles":"bool", "light":"f32",
          "position":"vec2", "velocity":"vec2", "frameCounter":"i32"}

def gore(s, slot=0):
    sf2reg(s, "Terraria.Main", "gore"); regidx(s, slot)

def snap(s, tag):
    for name, kind in FIELDS.items():
        if os.environ.get("ONLY_FIELD") and name != os.environ["ONLY_FIELD"]: continue
        gore(s); regf(s,name)
        if os.environ.get("FIELD_TYPES"):
            callreg(s,tag+".ftype","GetType",ret="reg")
            callreg(s,tag+"."+name,"ToString",ret="str")
        elif kind == "i32": toint(s, tag+"."+name)
        else: regval(s, tag+"."+name, kind)
    if os.environ.get("FIELD_TYPES") or os.environ.get("ONLY_FIELD"): return
    for i in range(56): s.getf_idx(tag+".rng"+str(i), "rng", "SeedArray", i)
    sf2reg(s,"Terraria.Main","rand"); regf(s,"inext"); toint(s,tag+".index")

def main():
    before = steam_check()
    s, world = setup("cpgoreu")
    # These are fixture inputs, not a replacement for Gore or collision methods.
    s.fill(2800,560,3500,605)
    for x in range(2800,3501):
        for y in range(600,605): s.tile(dict(x=x,y=y,type=1))
    for y in range(580,600): s.tile(dict(x=3010,y=y,type=1))
    cases=[]
    modes = [(5,-3,1),(-5,-3,1),(0,0,0.5),(40,-4,1.2)]
    if os.environ.get("SMOKE"): modes=modes[:1]
    for typ in (151,152,153):
        sf2reg(s,"Terraria.Main","instance"); callreg(s,"loadGore","LoadGore",[("i32",typ)])
        for mode,(vx,vy,scale) in enumerate(modes):
            for slot in range(600): gore(s,slot); regsetf(s,"active","bool",False)
            seed=9100+len(cases)
            s.seed(seed)
            newobj(s,"Microsoft.Xna.Framework.Vector2, FNA",[("f32",48000), ("f32",9440)]); stash(s,50)
            newobj(s,"Microsoft.Xna.Framework.Vector2, FNA",[("f32",vx), ("f32",vy)]); stash(s,51)
            tag="g"+str(len(cases))
            callstatic_aq(s,tag+".slot","Terraria.Gore, TerrariaServer","NewGore",
                          [("slot",50),("slot",51),("i32",typ),("f32",scale)],ret="i32")
            snap(s,tag+".initial")
            frames=4 if os.environ.get("SMOKE") else 900
            for tick in range(frames):
                gore(s); callreg(s,tag+".update"+str(tick),"Update")
                snap(s,tag+".t"+str(tick))
            cases.append(dict(tag=tag,type=typ,seed=seed,position=[48000,9440],velocity=[vx,vy],scale=scale,frames=frames))
    try:
        result, log=run_named("cpgoreu",s)
    finally:
        import shutil
        if os.path.exists(world): os.remove(world)
        for f in ("cpgoreu.cmd.bin","cpgoreu.res.bin"):
            if os.path.exists(f): os.remove(f)
        shutil.rmtree("cpgoreu.save",ignore_errors=True)
        assert steam_check()==before
    flat={k:(v["ret"] if isinstance(v,dict) and "ret" in v else v) for k,v in result}
    if os.environ.get("ONLY_FIELD"):
        print("PASS field", os.environ["ONLY_FIELD"])
        return
    if os.environ.get("FIELD_TYPES"):
        types={n:flat["g0.initial."+n] for n in FIELDS}
        (GORE/"work/field-types.json").write_text(json.dumps(types,indent=2))
        print(types)
        return
    def state(tag):
        row={n:flat[tag+"."+n] for n in FIELDS}
        # regval f32 and Vector2 both preserve their raw Single bit patterns.
        row["random"]=[flat[tag+".rng"+str(i)] for i in range(56)]
        row["index"]=flat[tag+".index"]
        return row
    for c in cases:
        tag=c["tag"];c["slot"]=flat[tag+".slot"];c["initial"]=state(tag+".initial")
        c["rows"]=[state(tag+".t"+str(i)) for i in range(c["frames"])]
    output=GORE/"work"/("update-smoke.json" if os.environ.get("SMOKE") else "update.json")
    output.write_text(json.dumps(dict(steam=before,loadedTextures=True,arena=dict(box=[2800,560,3500,605],floor=[600,604],wall=[3010,580,599]),cases=cases),separators=(",",":")))
    print("PASS captured",len(cases),"cases",sum(c["frames"] for c in cases),"real Gore.Update calls")

if __name__=="__main__": main()
