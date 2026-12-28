#!/usr/bin/env python3
"""ReLogic DynamicSpriteFont.MeasureString and CreateWrappedText(text, 460f, Language.ActiveCulture.CultureInfo) (what
Utils.WordwrapString runs for the chat panel) on the real Mouse_Text / Item_Stack fonts (cllib stand-ins: real glyph
data, no GPU), for every en-US LegacyDialog / Guide text, the button labels, and constructed texts that reach the hard
breaks (a word wider than a line), runs of spaces, ignored control characters and newlines.
usage: cl_measure.py NAME -> work/NAME.json"""
import sys, json, re
from cllib import *
import craftlib
decode_extra(craftlib.CStream)

def texts():
    out = []
    for f in ("Legacy", "Town", ""):
        name = "Terraria.Localization.Content.en-US%s.json" % ("." + f if f else "")
        t = re.sub(r",(\s*[}\]])", r"\1", open(os.path.join(WORK, "lang", name), encoding="utf-8-sig").read())
        for sec, v in json.loads(t).items():
            if isinstance(v, dict) and (sec in ("LegacyDialog", "LegacyInterface") or sec.startswith("Guide") or sec.startswith("OldMan")):
                out += [x for x in v.values() if isinstance(x, str)]
    out += ["Close", "Help", "Crafting", "Curse", "Housing", " Happiness", "Levi", "Old Man", "Andrew", "",
            "W" * 80, "abc " + "m" * 120 + " def", "a  b   c    d", "x" * 30 + "\n" + "y" * 30, "tab\there\x01x",
            "Mm " * 60, "!" * 70, "I" * 300, " leading and trailing  ", "ä é ñ ß Ω — “quoted” … ‘s’"]
    return [t for t in out if "[" not in t and "\r" not in t]

if __name__ == "__main__":
    name = sys.argv[1]
    T = texts()
    s, world = build(name)
    sizes, fonts = chat_assets(s)
    callstatic_aq(s, "cult", "Terraria.Localization.Language, TerrariaServer", "get_ActiveCulture", [], ret="reg")
    regf(s, "CultureInfo"); stash(s, 40)
    for k, t in enumerate(T):
        for fk, field in (("m", "MouseText"), ("i", "ItemStack")):
            sf2reg(s, "Terraria.GameContent.FontAssets", field); regf(s, "<Value>k__BackingField")
            callreg(s, "%s%d.size" % (fk, k), "MeasureString", [("str", t)], ret="reg"); regval(s, "%s%d.measure" % (fk, k), "vec2")
        sf2reg(s, "Terraria.GameContent.FontAssets", "MouseText"); regf(s, "<Value>k__BackingField")
        callreg(s, "w%d" % k, "CreateWrappedText", [("str", t), ("f32", 460.0), ("slot", 40)], ret="str")
    res, log = run_named(name, s); os.remove(world)
    flat = dict((t, v["ret"] if isinstance(v, dict) and "ret" in v else v) for t, v in res)
    json.dump(dict(texts=T, measure=[[flat["m%d.measure" % k], flat["i%d.measure" % k]] for k in range(len(T))],
                   wrapped=[flat["w%d" % k] for k in range(len(T))]), open(os.path.join(WORK, name + ".json"), "w"))
    print(len(T), "texts")
