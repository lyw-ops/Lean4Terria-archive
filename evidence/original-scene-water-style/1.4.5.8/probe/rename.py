#!/usr/bin/env python3
"""Batch 2b - chest Rename, vanilla 1.4.5.8, English language loaded. Dresser 21 (3218,602, tile 88 frameX 378) opened
by a native right-click on a fresh world copy per scenario.
Vanilla path: button ID 5 "Rename" -> ChestUI.RenameChest -> IngameFancyUI.OpenVirtualKeyboard(2).
UIVirtualKeyboard.CanDisplay(2) is always true, so desktop renaming also opens the virtual keyboard panel
(new UIVirtualKeyboard(label, npcChatText, submit, cancel, 0, allowEmpty=true?, maxLength 20)). The panel constructor
needs client textures and throws on the server build, so the panel is replaced by a transcription:
  prelude (OpenVirtualKeyboard IL_0048..IL_0141): npcChatText = chest.name; defaultChestName = Lang.dresserType[frameX/54];
           if npcChatText == "" then npcChatText = defaultChestName; editChest = true
  typing:  UITextBox.SetText -> vanilla Utils.TrimUserString(text, 20) (called in the host), CopyTextToChest -> npcChatText
  submit:  <>c.<OpenVirtualKeyboard>b__10_2 = ChestUI.RenameChestSubmit(Main.player[myPlayer]) (+ IngameFancyUI.Close)
  cancel:  <>c.<OpenVirtualKeyboard>b__10_3 = ChestUI.RenameChestCancel() (+ IngameFancyUI.Close)
Persistence: WorldFile.SaveWorld, fresh-process reload of the chest name, chestcodec on the saved file.
-> work/rename_<scenario>.json, work/rename_summary.json"""
import sys, shutil
from uilib import *
import chestcodec
SRC = os.path.join(HERE, "source", "seed42_small.wld")
NAMES = {"utf8_emoji": "Lean测试🙂箱", "long_40": "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmn", "spaces_kept": "  two  spaces  ",
         "surrogate_at_20": "ABCDEFGHIJKLMNOPQRS🙂Z", "exactly_20": "12345678901234567890"}
def lang(s): s.callm2("lang", "sfield", "SetLanguage", [("i32", 1)], static_type="Terraria.Localization.LanguageManager", static_field="Instance")

def probe_default():
    s = CStream(); host_base(s); lang(s)
    sf2reg(s, "Terraria.Lang", "dresserType"); regidx(s, 378 // 54); s.callm2("d", "reg", "get_Value", [], ret="str")
    res, _ = run_named("rename_default", s); return dict(res)["d"]["ret"]
DEFAULT = probe_default()

def state(s, tag):
    s.gets(tag + ".edit", "Terraria.Main", "editChest", "bool"); gets_str(s, tag + ".text", "Terraria.Main", "npcChatText")
    chest_reg(s, 21); regf(s, "name"); s.callm2(tag + ".name", "reg", "ToString", [], ret="str")
def st(r, tag): return dict(editChest=r[tag + ".edit"], npcChatText=r[tag + ".text"], chest_name=r[tag + ".name"]["ret"])

def scenario(name, typed, action, preset_name=None):
    wcopy = os.path.join(HERE, "work", "rename_%s.wld" % name)
    for e in ("", ".bak"):
        if os.path.exists(wcopy + e): os.remove(wcopy + e)
    shutil.copyfile(SRC, wcopy); os.chmod(wcopy, 0o644)
    def pre(s):
        lang(s)
        if preset_name is not None: chest_reg(s, 21); regsetf(s, "name", "str", preset_name)
    f = Session([], box=(3212, 600, 3221, 604), name="rename_" + name, chests=True, pre=pre, world=wcopy, **STAND)
    for _ in range(10): f.tick("settle")
    f.tick("hover", (), (3218, 602)); f.tick("rclick", {"MouseRight"}, (3218, 602))
    for _ in range(3): f.tick("open", (), (3218, 602))
    s = f.s; state(s, "s0")
    s.callm2("vk", "static", "CanShowVirtualKeyboard", [("i32", 2)], ret="bool", static_type="Terraria.UI.IngameFancyUI")
    # Rename button frame -> OpenVirtualKeyboard(2) prelude (transcribed)
    s.setf("Main", "mouseLeft", "bool", True); s.setf("Main", "mouseLeftRelease", "bool", True); s.setf("player", "mouseInterface", "bool", True)
    start = preset_name if preset_name else DEFAULT
    s.setstr("Main", "npcChatText", start); s.setstr("Main", "defaultChestName", DEFAULT); s.setf("Main", "editChest", "bool", True)
    state(s, "s1")
    if typed is not None:
        s.callm2("trim", "static", "TrimUserString", [("str", typed), ("i32", 20)], ret="str", static_type="Terraria.Utils")
    f2 = None
    box0, ticks = f.run(); r = dict(f.res)
    trimmed = r["trim"]["ret"] if typed is not None else None
    # second pass, same process content plus the text write + action (the trimmed text is now known)
    f = Session([], box=(3212, 600, 3221, 604), name="rename_" + name, chests=True, pre=pre, world=wcopy, **STAND)
    for _ in range(10): f.tick("settle")
    f.tick("hover", (), (3218, 602)); f.tick("rclick", {"MouseRight"}, (3218, 602))
    for _ in range(3): f.tick("open", (), (3218, 602))
    s = f.s
    s.setf("Main", "mouseLeft", "bool", True); s.setf("Main", "mouseLeftRelease", "bool", True); s.setf("player", "mouseInterface", "bool", True)
    s.setstr("Main", "npcChatText", start); s.setstr("Main", "defaultChestName", DEFAULT); s.setf("Main", "editChest", "bool", True)
    if trimmed is not None: s.setstr("Main", "npcChatText", trimmed)
    state(s, "s2")
    if action == "save":
        s.callm2("submit", "static", "RenameChestSubmit", [("player", None)], static_type="Terraria.UI.ChestUI")
    else:
        s.callm2("cancel", "static", "RenameChestCancel", [], static_type="Terraria.UI.ChestUI")
    state(s, "s3"); gets_str(s, "blockKey", "Terraria.Main", "blockKey")
    save_world(s)
    f.run(); r2 = dict(f.res)
    s3 = CStream(); host_base(s3, wcopy); chest_reg(s3, 21); regf(s3, "name"); s3.callm2("n", "reg", "ToString", [], ret="str")
    res3, _ = run_named("rename_reload_" + name, s3)
    rec = [c for c in chestcodec.decode_file(wcopy)[0]["chests"] if c["file_index"] == 21][0]
    out = dict(scenario=name, typed=typed, action=action, preset_name=preset_name, defaultChestName=DEFAULT,
               CanShowVirtualKeyboard2=r["vk"]["ret"], opened=st(r, "s0"), after_rename_prelude=st(r, "s1"),
               text_after_TrimUserString_20=trimmed, before_action=st(r2, "s2"), after_action=st(r2, "s3"),
               blockKey_after=r2["blockKey"], reloaded_name=dict(res3)["n"]["ret"], codec_name=rec["name"],
               name_utf16_units=len(rec["name"].encode("utf-16-le")) // 2, name_utf8_bytes=len(rec["name"].encode("utf-8")))
    json.dump(out, open("work/rename_%s.json" % name, "w"), indent=1, ensure_ascii=False)
    print("==", name, json.dumps({k: out[k] for k in ("typed", "text_after_TrimUserString_20", "after_action", "reloaded_name", "name_utf16_units", "name_utf8_bytes")}, ensure_ascii=False))
    return out

SUM = {}
JOBS = [(n, t, "save", None) for n, t in NAMES.items()] + [("cancel", "Should not stick", "cancel", None),
        ("default_name_submitted", None, "save", None), ("named_then_default_typed", DEFAULT, "save", "Old Name")]
for n, t, a, p in JOBS:
    if len(sys.argv) > 1 and n not in sys.argv[1:]: continue
    SUM[n] = scenario(n, t, a, p)
json.dump(SUM, open("work/rename_summary.json", "w"), indent=1, ensure_ascii=False)
