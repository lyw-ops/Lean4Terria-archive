"""NPCID.Sets.NPCPortraits for the Guide (22) and the Old Man (37): provider type, selector entries, texture paths, frames
usage: cl_portraits.py NAME [kinds.json]  -> work/NAME.json"""
import sys, json
from cllib import *
import craftlib
decode_extra(craftlib.CStream)
TYPES = (22, 37)
def prov(s, typ):
    sf2reg(s, "Terraria.ID.NPCID+Sets", "NPCPortraits"); callreg(s, "x", "get_Item", [("i32", typ)], ret="reg")
def basic_fields(s, tag, nav):
    nav(); regf(s, "TexturePath"); regstr(s, tag + ".path")
    for f in ("HorizontalFrames", "VerticalFrames", "FrameX", "FrameY", "PaddingX", "PaddingY"):
        nav(); regf(s, f); regval(s, tag + "." + f, "i32")
if __name__ == "__main__":
    name = sys.argv[1]; kinds = json.load(open(sys.argv[2])) if len(sys.argv) > 2 else None
    s, world = build(name)
    for typ in TYPES:
        prov(s, typ); regstr(s, "p%d.kind" % typ)
        if kinds is None: continue
        if kinds["p%d.kind" % typ].endswith("NPCPortraitSelector"):
            prov(s, typ); regf(s, "_entries"); callreg(s, "p%d.n" % typ, "get_Count", [], ret="i32")
            for i in range(kinds.get("p%d.n" % typ, 0)):
                nav = lambda i=i, typ=typ: (prov(s, typ), regf(s, "_entries"), callreg(s, "y", "get_Item", [("i32", i)], ret="reg"), regf(s, "Portrait"))
                nav(); regstr(s, "p%d.e%d.kind" % (typ, i))
                basic_fields(s, "p%d.e%d" % (typ, i), nav)
                nav2 = lambda i=i, typ=typ: (prov(s, typ), regf(s, "_entries"), callreg(s, "y", "get_Item", [("i32", i)], ret="reg"), regf(s, "Condition"))
        else:
            basic_fields(s, "p%d" % typ, lambda typ=typ: prov(s, typ))
    res, log = run_named(name, s); os.remove(world)
    out = dict((t, v["ret"] if isinstance(v, dict) and "ret" in v else v) for t, v in res)
    out = {k: v for k, v in out.items() if k.startswith("p") and not k.startswith("pl.")}
    json.dump(out, open(os.path.join(WORK, name + ".json"), "w"), indent=1); print(out)
