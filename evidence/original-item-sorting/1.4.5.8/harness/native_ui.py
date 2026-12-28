#!/usr/bin/env python3
"""End-to-end: open dresser 21 (seed42 dungeon) and a Void Vault placed at spawn by native right-click, then fire
ChestUI button 4 (Sort Items) the way ChestUI.DrawButton does on a click frame. Contents = two blind cases.
-> ../results/native_ui.json (same format as sort_cases.py)"""
import json
from sortlib import *
from uilib import run_button, open_dresser21, open_void_vault
import craftlib
craftlib.WORLD = fresh_world()          # the Session helpers load this read-only-source copy
blind = json.load(open(os.path.join(HERE, "..", "cases", "blind_911317.json")))
def english(s):
    s.callm2("setlang", "sfield", "SetLanguage", [("i32", 1)], static_type="Terraria.Localization.LanguageManager", static_field="Instance")
out = []
for opener, case in ((open_dresser21, blind[0]), (open_void_vault, blind[1])):
    cont = [(a[0], a[1], a[2], a[3], bool(a[4])) for a in case["slots"]]
    r = run_button(opener, "native_" + case["name"], [], cont, 4, "native right-click + button 4", extra_pre=english)
    out.append(dict(name="native_" + r["container"] + "_" + case["name"], kind="chest", holder=r["container"],
                    multipliers=[1.0, 1.0, 1.0, 1.0], size=40, player_chest=r["player_chest"], inventory_open=r["inventory_open"],
                    before=r["container_before"], after=r["container_after"]))
    print(out[-1]["name"], "player.chest", r["player_chest"], "inventory open", r["inventory_open"])
json.dump(out, open(os.path.join(HERE, "..", "results", "native_ui.json"), "w"), indent=0)
