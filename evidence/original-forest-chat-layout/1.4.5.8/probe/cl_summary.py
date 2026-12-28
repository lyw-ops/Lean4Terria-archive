import json, sys, struct, collections
D = json.load(open(sys.argv[1])); F = D["flat"]
f = lambda b: round(struct.unpack("<f", struct.pack("<I", b))[0], 3)
for d in D["draws"]:
    t = d["tag"]; c = D["configs"][d["cfg"]]
    if d["kind"] not in ("away", "click", "held") and "-a" not in sys.argv: continue
    sp = F[t + ".sprites"]
    tex = collections.Counter(x["tex"].split(".page")[0] for x in sp)
    print(t, c["vp"], "npc", c["npc"], "day" if c["day"] else "night", "homeless" if c["homeless"] else "", c["text"], d["kind"], d["mouse"],
          "| sw", F[t + ".in.screenWidth"], "mouse", F[t + ".in.mouseX"], F[t + ".in.mouseY"], "lines", F[t + ".out.lines"], "need", F[t + ".out.neededLines"],
          "hov", F[t + ".out.lastHovered"], "mi", int(F[t + ".out.mouseInterface"]), "talk", F[t + ".out.talkNPC"], "craft", int(F[t + ".out.InGuideCraftMenu"]),
          "| sprites", dict(tex), "| text", F[t + ".in.text"][:50], "->", F[t + ".out.text"][:30], "| name", F[t + ".in.name"])
