#!/usr/bin/env python3
"""Guide crafting capture (gc_capture.py) -> line-oriented case file for replay/GuideCrafting.lean.

usage: gc_tolean.py work/NAME.json OUT.txt
Lines (f32 as uint32 bits; an item is TYPE:STACK:PREFIX:FAV, 0:0:0:0 for air):
  fixture TILERANGEX TILERANGEY PLAYERW PLAYERH
  npc SLOT ACTIVE TYPE TOWN X Y W H FRAMEW FRAMEH        (the talk NPCs, as the guide-dialogue replay reads them)
  material T ...                                          (item types with Item.material, from the real SetDefaults)
  retain C ...                                            (ItemSlot.retainFavoriteOnMoveAt contexts)
  talk PART TALKNPC TEXTKEY X Y                           (the chat the right-click opened; player stand)
  start PART STATE / step K PART KIND ARGS... / out K STATE
STATE = key=value tokens: guide mouse inv (58 items) fav (slots 10..14) focus num avail (first num) tail (1 when the
rest of availableRecipe is 0) split prevent menu open talk text pos items (world items TYPE:STACK, ';')."""
import sys, os, json, re, struct
HERE = os.path.dirname(os.path.abspath(__file__))

def load_lang():
    keys = {}
    for f in ("Legacy", "Town", "Game", ""):
        name = "Terraria.Localization.Content.en-US%s.json" % ("." + f if f else "")
        t = re.sub(r",(\s*[}\]])", r"\1", open(os.path.join(HERE, "work", "lang", name), encoding="utf-8-sig").read())
        for sec, v in json.loads(t).items():
            if isinstance(v, dict) and (sec == "LegacyDialog" or sec.startswith("Guide")):
                for k, txt in v.items(): keys["%s.%s" % (sec, k)] = txt
    return keys, [(k, re.compile("^" + ".*".join(re.escape(p) for p in re.split(r"\{[^}]*\}", txt)) + "$", re.S))
                  for k, txt in keys.items()]
KEYS, PATS = load_lang()

def key_of(text):
    if text in ("", None): return "-"
    hits = [k for k, rx in PATS if rx.match(text)]
    if len(hits) > 1:
        exact = [k for k in hits if KEYS[k] == text]
        if len(exact) == 1: hits = exact
    assert len(hits) == 1, (text[:80], hits[:5])
    return hits[0]

def main():
    D = json.load(open(sys.argv[1])); F = D["flat"]
    bits = lambda x: struct.unpack("<I", struct.pack("<f", x))[0]
    item = lambda p: "%d:%d:%d:%d" % (F[p + ".type"], F[p + ".stack"], F[p + ".prefix"], int(F[p + ".favorited"]))
    def state(t):
        toks = ["guide=" + item(t + ".guide"), "mouse=" + item(t + ".mouse")]
        favs = {k: F["%s.slot%d.favorited" % (t, k)] for k in (10, 11, 12, 13, 14)}
        toks.append("inv=" + ",".join("%d:%d:%d:%d" % (a, b, c, int(favs.get(k, False))) for k, (a, b, c) in enumerate(F[t + ".inv"][:58])))
        num = F[t + ".numAvailableRecipes"]
        toks += ["focus=%d" % F[t + ".focusRecipe"], "num=%d" % num]
        if t + ".avail" in F:
            av = [x for x in F[t + ".avail"] if not isinstance(x, list)]      # DUMPARR int[] ends with ['len', n]
            assert len(av) == D["maxRecipes"], len(av)
            toks += ["avail=" + (",".join(str(x) for x in av[:num]) or "-"), "tail=%d" % int(all(x == 0 for x in av[num:]))]
        toks += ["split=%d" % F[t + ".stackSplit"], "prevent=%d" % int(F[t + "._preventCraftingBecauseClickWasUsedToChangeFocusedRecipe"]),
                 "menu=%d" % int(F[t + ".InGuideCraftMenu"]), "open=%d" % int(F[t + ".playerInventory"]),
                 "talk=%d" % F[t + ".talkNPC"], "text=" + key_of(F[t + ".text"]), "pos=%d,%d" % tuple(F[t + ".pos"])]
        if t + ".items" in F:
            toks.append("items=" + (";".join("%d:%d" % (x["type"], x["stack"]) for x in F[t + ".items"] if x) or "-"))
        return " ".join(toks)
    out = ["fixture %d %d %d %d" % (F["st:Terraria.Player:tileRangeX"], F["st:Terraria.Player:tileRangeY"], F["pl.width"], F["pl.height"])]
    for i in range(40):
        if not F["npc%d.active" % i]: continue
        x, y = F["npc%d.position" % i]
        frame = (F["guide.frame.Width"], F["guide.frame.Height"]) if i == 1 else (0, 0)
        out.append("npc %d 1 %d %d %d %d %d %d %d %d" % (i, F["npc%d.type" % i], int(F["npc%d.townNPC" % i]), x, y,
                   F["npc%d.width" % i], F["npc%d.height" % i], *frame))
    out.append("material " + " ".join(str(t + 1) for t, m in enumerate(D["materials"]) if m))
    out.append("retain " + " ".join(str(c) for c in D["slotflags"]["retainFavoriteOnMoveAt"]))
    sx, sy = D["stand"]
    k = 0; seen = set()
    for part, st in D["steps"]:
        if part not in seen:
            seen.add(part); t = "talk" + part
            out.append("talk %s %d %s %d %d" % (part, F[t + ".talkNPC"], key_of(F[t + ".text"]), bits(sx), bits(sy)))
            out.append("start %s %s" % (part, state(t)))
        out.append("step %d %s %s" % (k, part, " ".join(st)))
        if "s%d.guide.type" % k in F: out.append("out %d %s" % (k, state("s%d" % k)))
        k += 1
    open(sys.argv[2], "w").write("\n".join(out) + "\n")
    print("wrote", sys.argv[2], len(out), "lines;", k, "steps,", sum(1 for l in out if l.startswith("out ")), "snapshots")

main()
