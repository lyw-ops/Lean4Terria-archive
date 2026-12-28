#!/usr/bin/env python3
"""Guide interaction capture (guide_capture.py) -> line-oriented case file for replay/GuideDialogue.lean.

Every captured Main.npcChatText (en-US, substituted) is mapped back to its unique localization key (LegacyDialog.N,
GuideHelpText.Help_N, GuideHelpTextSpecific.Help_N, GuideSpecialText.*, GuideChatter.*) through the en-US json carried
by the installed assembly, placeholders such as {PlayerName} matching any text; an empty text is "-".

usage: guide_tolean.py work/NAME.json OUT.txt
Lines (f32 as uint32 bits):
  reach TILERANGEX TILERANGEY
  npc SLOT ACTIVE TYPE TOWN X Y W H FRAMEW FRAMEH          (Main.npc as HoverOverNPCs sees it)
  player W H
  hover TAG PX PY MX MY SEED TALK KEY RELEASE HOVERING BUBBLE NOTHROW T0..T55   (T: Main.rand table after the call)
  help CONTEXT K HELPTEXT KEY
  hctx CONTEXT FIELD VALUE ...                            (the inputs Main.HelpText reads, see the Lean HelpPlayer/HelpWorld)
  close K PX PY TALK KEY                                   (Player.Update with the player K px further left)
  closestart TALK KEY T0..T55 / closebtnstart TALK KEY T0..T55   (the talks opened before them, seeds 777 / 778)
  closebtn TALK KEY CORNERITEM"""
import sys, os, json, re, struct
HERE = os.path.dirname(os.path.abspath(__file__))

def load_lang():
    keys = {}
    for f in ("Legacy", "Town", "Game", ""):
        name = "Terraria.Localization.Content.en-US%s.json" % ("." + f if f else "")
        p = os.path.join(HERE, "work", "lang", name)
        t = re.sub(r",(\s*[}\]])", r"\1", open(p, encoding="utf-8-sig").read())
        for sec, v in json.loads(t).items():
            if not isinstance(v, dict): continue
            if sec == "LegacyDialog" or sec.startswith("Guide"):
                for k, txt in v.items(): keys["%s.%s" % (sec, k)] = txt
    pats = []
    for k, txt in keys.items():
        parts = re.split(r"\{[^}]*\}", txt)
        pats.append((k, re.compile("^" + ".*".join(re.escape(p) for p in parts) + "$", re.S)))
    return keys, pats

KEYS, PATS = load_lang()

def key_of(text):
    if text in ("", None): return "-"
    hits = [k for k, rx in PATS if rx.match(text)]
    if len(hits) > 1:      # prefer an exact (placeholder-free) match
        exact = [k for k in hits if KEYS[k] == text]
        if len(exact) == 1: hits = exact
    assert len(hits) == 1, (text[:80], hits[:5])
    return hits[0]

def main():
    D = json.load(open(sys.argv[1])); F = D["flat"]; pre = D["pre"]
    f32b = lambda x: struct.unpack("<I", struct.pack("<f", x))[0]
    out = ["reach %d %d" % (pre["st:Terraria.Player:tileRangeX"], pre["st:Terraria.Player:tileRangeY"])]
    for i in range(40):
        if not pre["npc%d.active" % i]: continue
        frame = (D["guide"]["frameW"], D["guide"]["frameH"]) if i == 1 else (0, 0)
        x, y = pre["npc%d.position" % i]
        w, h = pre["npc%d.width" % i], pre["npc%d.height" % i]
        out.append("npc %d 1 %d %d %d %d %d %d %d %d" % (i, pre["npc%d.type" % i], int(pre["npc%d.townNPC" % i]), x, y, w, h, *frame))
    out.append("player %d %d" % (D["player"]["w"], D["player"]["h"]))
    for p in D["probes"]:
        t = p["tag"]
        out.append("hover %s %d %d %d %d %d %d %s %d %d %d %d %s" % (t, f32b(p["px"]), f32b(p["py"]), p["mx"], p["my"], p["seed"],
                   F[t + ".talkNPC"], key_of(F[t + ".text"]), F[t + ".npcChatRelease"], F[t + ".HoveringOverAnNPC"], F[t + ".bubble"],
                   F[t + ".noThrow"], " ".join(str(F["%s.rng.rng%d" % (t, i)]) for i in range(56))))
    ci = 0
    while "c%d.help0.helpText" % ci in F:
        p = "c%d." % ci
        fields = []
        for k in range(58):
            fields += ["inv%d" % k, "%d,%d,%d,%d,%d" % tuple(F["%sinv%d.%s" % (p, k, f)] for f in ("type", "pick", "axe", "hammer", "shoot"))]
        fields += ["misc4", str(F[p + "misc4.type"])]
        for f in ("statLifeMax", "statManaMax", "statDefense", "difficulty", "anglerQuestsFinished", "wingsLogic"):
            fields += [f, str(F[p + "pl." + f])]
        fields += ["mountActive", str(int(F[p + "pl.mountActive"]))]
        for k in F:
            if k.startswith(p + "flag."): fields += [k[len(p + "flag."):], str(int(F[k]))]
        fields += ["adamantite", str(F[p + "oreAdamantite"])]
        npcs = ["%d,%d" % (F["%snpc%d.type" % (p, i)], int(F["%snpc%d.townNPC" % (p, i)])) for i in range(200) if F["%snpc%d.active" % (p, i)]]
        fields += ["npcs", ";".join(npcs)]
        out.append("hctx %d %s" % (ci, " ".join(fields)))
        k = 0
        while "%shelp%d.helpText" % (p, k) in F:
            out.append("help %d %d %d %s" % (ci, k, F["%shelp%d.helpText" % (p, k)], key_of(F["%shelp%d.text" % (p, k)])))
            k += 1
        ci += 1
    hook = F["arr:Terraria.Main:projHook"]
    out.append("projhook %s" % " ".join(str(x) for x in hook if not isinstance(x, list)))
    k = 0
    while "close%d.talkNPC" % k in F:
        x, y = F["close%d.pos" % k]
        out.append("close %d %d %d %d %s" % (k, x, y, F["close%d.talkNPC" % k], key_of(F["close%d.text" % k])))
        k += 1
    # the close / Close-button talks come after the Help contexts, which leave their world flags (hard mode etc.) and
    # spawned NPCs in place: the hctx line of the last context is the world GetChat sees here
    for s0, name in (("close.start.", "closestart"), ("closebtn.start.", "closebtnstart")):
        out.append("%s %d %s %s" % (name, F[s0 + "talkNPC"], key_of(F[s0 + "text"]),
                                    " ".join(str(F["%srng.rng%d" % (s0, i)]) for i in range(56))))
    out.append("closebtn %d %s %d" % (F["closebtn.talkNPC"], key_of(F["closebtn.text"]), F["closebtn.npcChatCornerItem"]))
    open(sys.argv[2], "w").write("\n".join(out) + "\n")
    print("wrote", sys.argv[2], len(out), "lines;", sum(1 for l in out if l.startswith("hover")), "hover probes,",
          sum(1 for l in out if l.startswith("help ")), "help presses,", sum(1 for l in out if l.startswith("close ")), "close updates")

main()
