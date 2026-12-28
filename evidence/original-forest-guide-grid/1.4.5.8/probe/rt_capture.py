#!/usr/bin/env python3
"""Resident dialogue text, vanilla 1.4.5.8 en-US, through the private Mono host (a private copy of TerrariaServer.exe,
whose en-US localization resources are byte-identical to the desktop Terraria.exe's; checked by rt_tolean.py).

usage: rt_capture.py NAME [--trial]     -> work/NAME.json

Fixture: the seed-42 small world of the guide-dialogue workspace (Old Man in slot 0, Guide in slot 1), player 1,
LanguageManager.Instance.SetLanguage(1) (en-US), as the desktop client runs. Then, per environment:

  base      day, player "Ann", world "Probe World", the world's own NPCs, no talk NPC, the default input profile
  night     night, blood moon, eclipse, rain, hard mode, crimson, every substitution boss flag, player "Zoë {0} %s",
            world "Wörld {1}", Bartender / Merchant / Tax Collector / Angler / Golfer added (NPC.NewNPC) with given names (the Golfer's empty), talking to
            the homeless Bartender, 7 angler quests, 3 deaths, Options.DisableQuickTrash, DisableLeftShiftTrashCan,
            Main.ReversedUpDownArmorSetBonuses, Main.cInv = "I"
  yoraiz0r  base, with PlayerInput.SetSelectedProfile("Yoraiz0r's Pick") (its keyboard block equals the default's)
  rebound   base, the selected profile's InputModes[Keyboard].KeyStatus lists edited in place (REBIND below)

and records the substitution inputs it set and read back (statics, every active NPC's type and GivenOrTypeName,
LocalPlayer.ZoneGraveyard), Language.GetTextValue(key) for every key (base: all keys with their UnformattedValue;
night / yoraiz0r: every key whose text has a '{'), PlayerInput.GenerateInputTag_ForCurrentGamemode(true / false, t)
for every known trigger, Lang.dialog(n) for the Guide / Old Man / Help legacy lines, and NPC.GetChat() of the Old Man
(day, night weak, night strong, remix day) and the Guide (day, night, blood moon) on 40 seeded Main.rand streams each."""
import sys, json, os, re
from cllib import *
import craftlib
decode_extra(craftlib.CStream)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "tools"))
from clr_meta import Meta

APP = os.environ.get("TERRARIA_APP", os.path.expanduser("~/Library/Application Support/Steam/steamapps/common/Terraria/Terraria.app"))
LANG = "Terraria.Localization.Language"
PI = "Terraria.GameInput.PlayerInput"
OLDMAN, GUIDE = 0, 1
TRIGGERS = ["MouseLeft", "MouseRight", "Up", "Down", "Left", "Right", "Jump", "Throw", "Inventory", "Grapple", "SmartSelect",
            "SmartCursor", "QuickMount", "QuickHeal", "QuickMana", "QuickBuff", "MapZoomIn", "MapZoomOut", "MapAlphaUp",
            "MapAlphaDown", "MapFull", "MapStyle", "Hotbar1", "Hotbar2", "Hotbar3", "Hotbar4", "Hotbar5", "Hotbar6", "Hotbar7",
            "Hotbar8", "Hotbar9", "Hotbar10", "HotbarMinus", "HotbarPlus", "DpadRadial1", "DpadRadial2", "DpadRadial3",
            "DpadRadial4", "RadialHotbar", "RadialQuickbar", "DpadSnap1", "DpadSnap2", "DpadSnap3", "DpadSnap4", "MenuUp",
            "MenuDown", "MenuLeft", "MenuRight", "LockOn", "ViewZoomIn", "ViewZoomOut", "Loadout1", "Loadout2", "Loadout3",
            "PreviousLoadout", "NextLoadout", "ToggleCameraMode", "ToggleCreativeMenu", "ArmorSetAbility", "Dash"]
BOOL_STATICS = [("Terraria.Main", "dayTime"), ("Terraria.Main", "bloodMoon"), ("Terraria.Main", "eclipse"),
                ("Terraria.Main", "raining"), ("Terraria.Main", "hardMode"), ("Terraria.Main", "remixWorld"),
                ("Terraria.WorldGen", "crimson"), ("Terraria.NPC", "downedMoonlord"), ("Terraria.NPC", "downedGolemBoss"),
                ("Terraria.NPC", "downedFishron"), ("Terraria.NPC", "downedFrost"), ("Terraria.NPC", "downedMartians"),
                ("Terraria.NPC", "downedHalloweenKing"), ("Terraria.NPC", "downedChristmasIceQueen"),
                ("Terraria.UI.ItemSlot+Options", "DisableQuickTrash"), ("Terraria.UI.ItemSlot+Options", "DisableLeftShiftTrashCan"),
                ("Terraria.Main", "ReversedUpDownArmorSetBonuses")]
EXTRA_NPCS = [(2, 550, "Brewster"), (3, 17, "Mabel"), (4, 441, "Taxman {Merchant}"), (5, 369, "Kid"), (6, 588, "")]   # NewNPC fills the free slots 2 .. 6

# trigger -> keyboard keys after the edit (multi-key, cleared, a mouse button that LocalizeKey leaves raw)
REBIND = {"MouseRight": ["Mouse2", "F"], "MouseLeft": ["Mouse1", "Mouse3"], "Jump": [], "QuickMount": ["T"],
          "SmartSelect": ["RightShift", "Mouse2"], "LockOn": ["Q"], "Grapple": ["Mouse1", "E", "G"]}

def rebind(s):
    for t, keys in REBIND.items():
        sf2reg(s, PI, "_currentProfile"); regf(s, "InputModes"); callreg(s, "x", "get_Item", [("i32", 0)], ret="reg")
        regf(s, "KeyStatus"); callreg(s, "x", "get_Item", [("str", t)], ret="reg"); stash(s, 11)
        unstash(s, 11); callreg(s, "x", "Clear", [])
        for k in keys:
            unstash(s, 11); callreg(s, "x", "Add", [("str", k)])

# synthetic files for vanilla LoadLanguageFromFileTextJson(text, true) (Newtonsoft): comments, trailing commas, a repeated
# key, escapes, a substitution; the last two use Newtonsoft-only syntax (single quotes, an unquoted name) that the Lean
# reader refuses as a boundary
JSON_DOCS = [
    '// leading comment\n{\n  "RtJson": { /* block */ "A": "first", "B": "line\\none \\u00e9\\t\\"q\\" \\/ \\\\", "A": "last",\n'
    '    "C": "Hi {PlayerName}{?Day}, day{?!Day}, night", // tail\n  },\n  "RtJson2": { "D": "{$RtJson.A} {$RtJson.Missing}" },\n}\n',
    '{"RtJsonQ": {"E": \'single\'}}',
    '{RtJsonU: {"F": "unquoted category"}}',
]
JSON_KEYS = ["RtJson.A", "RtJson.B", "RtJson.C", "RtJson2.D", "RtJsonQ.E", "RtJsonU.F"]

def en_us_keys():
    """every Category.Key of the en-US files, read here with Python's own JSON (comments / trailing commas stripped)"""
    m = Meta(os.path.join(APP, "Contents/Resources/TerrariaServer.exe"))
    keys, raw = [], {}
    for name, off, impl in m.resources():
        if name.startswith("Terraria.Localization.Content.en-US") and name.endswith(".json"):
            t = bytes(m.resource_bytes(name)).decode("utf-8-sig")
            t = re.sub(r",(\s*[}\]])", r"\1", t)
            for cat, kv in json.loads(t).items():
                for k, v in kv.items():
                    key = cat + "." + k
                    if key not in raw: keys.append(key)
                    raw[key] = v
    return keys, raw

def text(s, tag, key):
    s.callm2(tag, "static", "GetTextValue", [("str", key)], ret="str", static_type=LANG)

def unformatted(s, tag, key):
    s.callm2("x", "static", "GetText", [("str", key)], ret="reg", static_type=LANG)
    callreg(s, tag, "get_UnformattedValue", [], ret="str")

def record_env(s, p):
    for t, f in BOOL_STATICS: s.gets("%sst.%s.%s" % (p, t, f), t, f, "bool")
    sf2reg(s, "Terraria.Main", "worldName"); regstr(s, p + "worldName")
    sf2reg(s, "Terraria.Main", "cInv"); regstr(s, p + "cInv")
    sf2reg(s, "Terraria.Main", "FavoriteKey"); regstr(s, p + "favoriteKey")
    player_reg(s); regf(s, "name"); regstr(s, p + "playerName")
    player_reg(s); s.callm2(p + "talkNPC", "reg", "get_talkNPC", [], ret="i32")
    player_reg(s); s.callm2(p + "graveyard", "reg", "get_ZoneGraveyard", [], ret="bool")
    player_reg(s); regf(s, "anglerQuestsFinished"); regval(s, p + "angler", "i32")
    player_reg(s); regf(s, "numberOfDeathsPVE"); regval(s, p + "deaths", "i32")
    s.callm2(p + "usingGamepad", "static", "get_UsingGamepad", [], ret="bool", static_type=PI)
    for i in range(200):
        npc_reg(s, i); regf(s, "active"); regval(s, "%snpc%d.active" % (p, i), "bool")
        npc_reg(s, i); regf(s, "type"); regval(s, "%snpc%d.type" % (p, i), "i32")
        npc_reg(s, i); regf(s, "homeless"); regval(s, "%snpc%d.homeless" % (p, i), "bool")
        npc_reg(s, i); callreg(s, "%snpc%d.name" % (p, i), "get_GivenOrTypeName", [], ret="str")

def tags(s, p):
    for t in TRIGGERS:
        for g in (True, False):
            s.callm2("%stag.%s.%d" % (p, t, g), "static", "GenerateInputTag_ForCurrentGamemode", [("bool", g), ("str", t)],
                     ret="str", static_type=PI)

def set_night(s):
    for t, f in BOOL_STATICS:
        sets(s, t, f, "bool", f not in ("dayTime", "remixWorld"))
    s.setstr("Main", "cInv", "I")
    s.setstr("Main", "worldName", "Wörld {1}")
    player_reg(s); regsetf(s, "name", "str", "Zoë {0} %s")
    for slot, typ, given in EXTRA_NPCS:
        s.callm2("spawn%d" % slot, "static", "NewNPC", [("null", None), ("i32", 33500 + 40 * slot), ("i32", 4896), ("i32", typ),
                 ("i32", 0), ("f32", 0.0), ("f32", 0.0), ("f32", 0.0), ("f32", 0.0), ("i32", 255)], ret="i32", static_type="Terraria.NPC")
        npc_reg(s, slot); regsetf(s, "homeless", "bool", True)
        npc_reg(s, slot); regsetf(s, "_givenName", "str", given)
    player_reg(s); s.callm2("talk", "reg", "SetTalkNPC", [("i32", 2)])
    player_reg(s); regsetf(s, "anglerQuestsFinished", "i32", 7)
    player_reg(s); regsetf(s, "numberOfDeathsPVE", "i32", 3)

def set_base(s):
    for t, f in BOOL_STATICS: sets(s, t, f, "bool", f == "dayTime")
    s.setstr("Main", "cInv", "Escape")
    s.setstr("Main", "worldName", "Probe World")
    player_reg(s); regsetf(s, "name", "str", "Ann")
    for slot, typ, given in EXTRA_NPCS:
        npc_reg(s, slot); regsetf(s, "active", "bool", False)
    player_reg(s); s.callm2("talk", "reg", "SetTalkNPC", [("i32", -1)])
    player_reg(s); regsetf(s, "anglerQuestsFinished", "i32", 0)
    player_reg(s); regsetf(s, "numberOfDeathsPVE", "i32", 0)

def chats(s, p, npc, states, n=40):
    for st, flags, stats in states:
        for f, v in flags.items(): s.setf("Main", f, "bool", v)
        for f, v in stats.items(): player_reg(s); regsetf(s, f, "i32", v)
        for k in range(n):
            seed = 5000 + 97 * k
            s.b += bytes([57]) + struct.pack("<i", seed)                     # SEEDRAND: Main.rand = new UnifiedRandom(seed)
            npc_reg(s, npc); callreg(s, "%schat.%s.%d" % (p, st, seed), "GetChat", [], ret="str")

def build_capture(name, trial):
    keys, raw = en_us_keys()
    s, world = build(name)
    s.callm2("setlang", "sfield", "SetLanguage", [("i32", 1)], static_type="Terraria.Localization.LanguageManager", static_field="Instance")
    s.gets("st.profileNull.check", "Terraria.Main", "dayTime", "bool")
    if trial:
        set_base(s); record_env(s, "base.")
        for k in ("GuideHelpText.Help_1065", "LegacyDialog.82", "Controls.LeftClick", "Misc.Ebonstone"):
            text(s, "base.text." + k, k)
        tags(s, "base.")
        return s, world, keys, raw
    s.callm2("pinit", "static", "Initialize", [], static_type=PI) if os.environ.get("RT_PINIT") else None
    braces = [k for k in keys if "{" in raw[k]]
    for env, setup in (("base", set_base), ("night", set_night), ("yoraiz0r", set_base), ("rebound", set_base)):
        setup(s)
        if env == "yoraiz0r":
            s.callm2("sel", "static", "SetSelectedProfile", [("str", "Yoraiz0r's Pick")], static_type=PI)
        if env == "rebound":
            s.callm2("sel", "static", "SetSelectedProfile", [("str", "Custom")], static_type=PI)
            rebind(s)
        record_env(s, env + ".")
        tags(s, env + ".")
        for k in (keys if env == "base" else braces):
            text(s, "%s.text.%s" % (env, k), k)
        if env == "base":
            for k in keys: unformatted(s, "raw." + k, k)
            for n in list(range(82, 93)) + list(range(170, 224)) + [331] + list(range(401, 405)):
                s.callm2("base.dialog.%d" % n, "static", "dialog", [("i32", n), ("bool", False)], ret="str", static_type="Terraria.Lang")
            weak, strong = {"statLifeMax": 100, "statDefense": 0}, {"statLifeMax": 400, "statDefense": 20}
            chats(s, "base.oldman.", OLDMAN, [("day", {"dayTime": True}, weak), ("nightweak", {"dayTime": False}, weak),
                                              ("nightlife", {"dayTime": False}, {"statLifeMax": 400, "statDefense": 5}),
                                              ("nightstrong", {"dayTime": False}, strong),
                                              ("remixday", {"dayTime": True, "remixWorld": True}, strong)])
            s.setf("Main", "remixWorld", "bool", False)
            chats(s, "base.guide.", GUIDE, [("day", {"dayTime": True, "bloodMoon": False}, {}),
                                            ("night", {"dayTime": False, "bloodMoon": False}, {}),
                                            ("bloodmoon", {"dayTime": False, "bloodMoon": True}, {})])
            for t, f in BOOL_STATICS: sets(s, t, f, "bool", f == "dayTime")
            player_reg(s); regsetf(s, "statLifeMax", "i32", 100); player_reg(s); regsetf(s, "statDefense", "i32", 0)
    # last: the synthetic JSON files, read by the vanilla loader into the live dictionary (copy commands are not re-run by
    # it: RtJson2.D stays unexpanded), then GetTextValue of their keys in the rebound environment (day, player "Ann")
    for doc in JSON_DOCS:
        s.callm2("json", "sfield", "LoadLanguageFromFileTextJson", [("str", doc), ("bool", True)],
                 static_type="Terraria.Localization.LanguageManager", static_field="Instance")
    for k in JSON_KEYS: text(s, "json.text." + k, k)
    s.callm2("selback", "static", "SetSelectedProfile", [("str", "Custom")], static_type=PI)
    return s, world, keys, raw

if __name__ == "__main__":
    name = sys.argv[1]
    trial = "--trial" in sys.argv
    s, world, keys, raw = build_capture(name, trial)
    res, log = run_named(name, s); os.remove(world)
    flat = dict((t, v["ret"] if isinstance(v, dict) and "ret" in v else v) for t, v in res)
    if trial:
        for k, v in flat.items():
            if not k.startswith("base.npc") or k.endswith(("0.name", "1.name")): print(k, repr(v)[:200])
        sys.exit(0)
    json.dump(dict(keys=keys, rebind=REBIND, json_docs=JSON_DOCS, flat=flat), open(os.path.join(WORK, name + ".json"), "w"), ensure_ascii=False)
    print(len(keys), "keys,", len(flat), "values")
