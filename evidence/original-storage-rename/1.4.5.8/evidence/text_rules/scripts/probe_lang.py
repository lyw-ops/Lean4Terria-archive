#!/usr/bin/env python3
"""Every text the rename flow reads, from vanilla 1.4.5.8 with en-US loaded:
Lang.chestType / chestType2 / dresserType (key + value, all entries), item names 3988 / 3813 / 4076,
Lang.inter[29..33, 47, 61, 63, 82], Language.GetTextValue for the keyboard labels. -> ../data/lang.json"""
import json
from sortlib import *
s = base()
ARR = ["chestType", "chestType2", "dresserType"]
N = {}
for a in ARR:
    sf2reg(s, "Terraria.Lang", a); s.callm2("len." + a, "reg", "get_Length", [], ret="i32")
res, _ = run("probe_lang_len", s); r = dict(res)
N = {a: r["len." + a]["ret"] for a in ARR}
s = base()
for a in ARR:
    for i in range(N[a]):
        sf2reg(s, "Terraria.Lang", a); regidx(s, i); regf(s, "Key"); s.callm2("%s.%d.key" % (a, i), "reg", "ToString", [], ret="str")
        sf2reg(s, "Terraria.Lang", a); regidx(s, i); s.callm2("%s.%d.value" % (a, i), "reg", "get_Value", [], ret="str")
for t in (3988, 3813, 4076):
    s.callm2("item.%d" % t, "static", "GetItemNameValue", [("i32", t)], ret="str", static_type="Terraria.Lang")
for i in (29, 30, 31, 32, 33, 47, 61, 63, 82):
    sf2reg(s, "Terraria.Lang", "inter"); regidx(s, i); regf(s, "Key"); s.callm2("inter.%d.key" % i, "reg", "ToString", [], ret="str")
    sf2reg(s, "Terraria.Lang", "inter"); regidx(s, i); s.callm2("inter.%d.value" % i, "reg", "get_Value", [], ret="str")
for k in ("UI.EnterNewName", "UI.EnterMessage", "UI.Save", "UI.Cancel", "UI.Submit", "UI.RestoreButton"):
    s.callm2("ui." + k, "static", "GetTextValue", [("str", k)], ret="str", static_type="Terraria.Localization.Language")
res, _ = run("probe_lang", s); r = dict(res)
out = {a: [dict(index=i, key=r["%s.%d.key" % (a, i)]["ret"], value=r["%s.%d.value" % (a, i)]["ret"]) for i in range(N[a])] for a in ARR}
out["items"] = {t: r["item.%d" % t]["ret"] for t in (3988, 3813, 4076)}
out["inter"] = {i: dict(key=r["inter.%d.key" % i]["ret"], value=r["inter.%d.value" % i]["ret"]) for i in (29, 30, 31, 32, 33, 47, 61, 63, 82)}
out["ui"] = {k[3:]: v["ret"] for k, v in res if k.startswith("ui.")}
json.dump(out, open(os.path.join(HERE, "..", "data", "lang.json"), "w"), indent=1, ensure_ascii=False)
print(N, out["items"], out["ui"]); print({i: v["value"] for i, v in out["inter"].items()})
print(out["chestType"][:3], out["dresserType"][:2], out["chestType2"][:5])
