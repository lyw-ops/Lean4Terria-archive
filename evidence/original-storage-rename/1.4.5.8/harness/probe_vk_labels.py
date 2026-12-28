"""Keyboard labels from vanilla 1.4.5.8 en-US: Lang.menu[235..238] (gamepad hints), UI.SpaceButton, UI.EnterButton. -> ../data/vk_labels.json"""
import json
from sortlib import *
s = base()
for i in (235, 236, 237, 238):
    sf2reg(s, "Terraria.Lang", "menu"); regidx(s, i); regf(s, "Key"); s.callm2("menu.%d.key" % i, "reg", "ToString", [], ret="str")
    sf2reg(s, "Terraria.Lang", "menu"); regidx(s, i); s.callm2("menu.%d.value" % i, "reg", "get_Value", [], ret="str")
for k in ("UI.SpaceButton", "UI.EnterButton"):
    s.callm2("ui." + k, "static", "GetTextValue", [("str", k)], ret="str", static_type="Terraria.Localization.Language")
res, _ = run("probe_vk_labels", s); r = dict(res)
out = {"menu": {i: dict(key=r["menu.%d.key" % i]["ret"], value=r["menu.%d.value" % i]["ret"]) for i in (235, 236, 237, 238)},
       "ui": {k[3:]: v["ret"] for k, v in res if k.startswith("ui.")}}
json.dump(out, open(os.path.join(HERE, "..", "data", "vk_labels.json"), "w"), indent=1, ensure_ascii=False); print(out)
