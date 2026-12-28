#!/usr/bin/env python3
"""Bird births of the Guide run (bird_capture.py) -> ../cases/birds.txt for replay/Bunny.lean.

Lines:  world ... (as critter_tolean.py, only activeTime and the frame values are read here)
        bird FRAME SLOT TYPE BOTTOM_X BOTTOM_Y      (NPC.NewNPC call of the spawn stage of FRAME)
        binit FIELD VALUE ...                       (the bird right after the spawn stage)
        xnb TYPE WIDTH HEIGHT FRAMECOUNT            (Content/Images/NPC_TYPE.xnb size, Main.npcFrameCount[TYPE])
usage: birds_tolean.py work/birds.json ../cases/birds.txt"""
import sys, os, json, struct, subprocess
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "tools"))
import importlib.util
spec = importlib.util.spec_from_file_location("ct", os.path.join(os.path.dirname(os.path.abspath(__file__)), "critter_tolean.py"))
src = open(spec.origin).read().replace("\nmain()\n", "\n")
ct = {"__file__": spec.origin, "__name__": "ct"}; exec(compile(src, spec.origin, "exec"), ct)
FIELDS = ct["FIELDS"] + ["aiStyle", "knockBackResist", "catchItem", "whoAmI"]
D = json.load(open(sys.argv[1])); F = D["flat"]
frames = [x for x in F["arr:Terraria.Main:npcFrameCount"] if not isinstance(x, list)]
out = ["world 4200 1200 0 0 4032 2520 %d %d %d %d %d" % (F["st:Terraria.NPC:activeTime"], F["get:Terraria.NPC:get_sWidth"],
       F["get:Terraria.NPC:get_sHeight"], 1 if F["st:Terraria.Main:dedServ"] else 0, frames[46])]
f32 = lambda b: struct.unpack("<f", struct.pack("<I", b & 0xFFFFFFFF))[0]
for k in D["frames"]:
    for i in range(16):
        if not F["f%d.S.n%d.active" % (k, i)] or F["f%d.P.n%d.active" % (k, i)]: continue
        p = "f%d.S.n%d." % (k, i)
        t = F[p + "type"]; w, h = F[p + "width"], F[p + "height"]
        pos = [f32(b) for b in F[p + "position"]]
        out.append("bird %d %d %d %d %d" % (k, i, t, int(pos[0]) + w // 2, int(pos[1]) + h))
        out.append("binit " + " ".join("%s %s" % (f, ct["bits"](F[p + f], f)) for f in FIELDS))
types = sorted({int(l.split()[3]) for l in out if l.startswith("bird ")} | {46, 298})
sizes = subprocess.run([sys.executable, "-I", os.path.join(os.path.dirname(os.path.abspath(__file__)), "tools", "xnb_size.py")]
                       + ["NPC_%d" % t for t in types], capture_output=True, text=True, check=True).stdout.split("\n")
for line in sizes:
    if not line.strip(): continue
    name, w, h = line.split()
    t = int(name[4:])
    out.append("xnb %d %s %s %d" % (t, w, h, frames[t]))
open(sys.argv[2], "w").write("\n".join(out) + "\n")
print("wrote", sys.argv[2], sum(1 for l in out if l.startswith("bird ")), "births;", [l for l in out if l.startswith("xnb")])
