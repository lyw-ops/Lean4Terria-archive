#!/usr/bin/env python3
"""Chat-layout capture (cl_capture.py) -> line-oriented case file for replay/ChatLayout.lean.
usage: cl_tolean.py work/NAME.json OUT.txt
  draw TAG KIND W H UISCALEBITS MX MY LEFT RELEASE MTC TIMEBITS NPC DAY HOMELESS COUNTER NAMEHEX TEXTHEX
  buttons LABELHEX ...                         (the _interactions' GetText(), in order)
  out UIW UIH UIMX UIMY LINES NEED HOVER MOUSEINTERFACE RELEASE COUNTER TALK CRAFT TEXTHEX
  s TEX SX SY SW SH DX DY DW DH OX OY RS RC DEPTH COLOR EFFECTS   (floats as uint32 bits)
  end"""
import sys, json, struct
D = json.load(open(sys.argv[1])); F = D["flat"]
bits = lambda x: struct.unpack("<I", struct.pack("<f", x))[0]
hx = lambda s: s.encode("utf-8").hex() or "-"
out = []
for d in D["draws"]:
    t = d["tag"]; c = D["configs"][d["cfg"]]; W, H, u = D["viewports"][c["vp"]]
    npc = 22 if c["npc"] == 1 else 37
    out.append("draw %s %s %d %d %d %d %d %d %d %d %d %d %d %d %d %s %s" % (t, d["kind"], W, H, bits(u), d["mouse"][0], d["mouse"][1],
               int(d["left"]), int(d["release"]), c["mtc"], bits(c["time"]), npc, int(c["day"]), int(c["homeless"]), c["counter"],
               hx(F[t + ".in.name"]), hx(F[t + ".in.text"])))
    out.append("buttons " + " ".join(hx(F["%s.out.button%d" % (t, k)]) for k in range(F[t + ".out.nbuttons"])))
    out.append("out %d %d %d %d %d %d %d %d %d %d %d %d %s" % (F[t + ".in.screenWidth"], F[t + ".in.screenHeight"], F[t + ".in.mouseX"],
               F[t + ".in.mouseY"], F[t + ".out.lines"], F[t + ".out.neededLines"], F[t + ".out.lastHovered"],
               int(F[t + ".out.mouseInterface"]), int(F[t + ".out.mouseLeftRelease"]), F[t + ".out.npcChatPortraitFrameCounter"],
               F[t + ".out.talkNPC"], int(F[t + ".out.InGuideCraftMenu"]), hx(F[t + ".out.text"])))
    for sp in F[t + ".sprites"]:
        out.append("s %s %s %d %d" % (sp["tex"], " ".join(str(b) for b in sp["f"]), sp["color"], sp["effects"]))
    out.append("end")
open(sys.argv[2], "w").write("\n".join(out) + "\n")
print("wrote", sys.argv[2], len(out), "lines;", len(D["draws"]), "draws")
