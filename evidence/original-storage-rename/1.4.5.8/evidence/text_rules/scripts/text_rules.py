#!/usr/bin/env python3
"""Rename text rules on vanilla 1.4.5.8 (en-US), each step through the original method.
  trim    Utils.TrimUserString(text, n)  (UITextBox.SetText with _maxLength n; Backspace = TrimUserString(t, len-1))
  frames  per frame: Main.GetInputText(text, false) with Main.keyInt / keyString / keyCount filled the way the IME key
          listener <ClientInitialize>b__1221_1 fills them (one UTF-16 unit per entry), Main.dedServ = false and
          FocusHelper.IsSelectedApplication = true; then Utils.TrimUserString(result, 20) = UIVirtualKeyboard.set_Text
          with the chest keyboard's 20-unit limit. Frames run in rounds, one host run per round; the text carried to
          the next round is the original's own output.
  tags    ChatManager.ParseMessage(text, default Color): snippet count, last snippet DeleteWhole and TextOriginal
  submit / cancel   ChestUI.RenameChestSubmit(Main.player[myPlayer]) / RenameChestCancel() on Main.chest[21]
usage: text_rules.py <cases.json> <results.json>"""
import json, sys
from sortlib import *
from uilib import gets_str

def units(s):
    b = s.encode("utf-16-le", "surrogatepass")
    return [int.from_bytes(b[i:i + 2], "little") for i in range(0, len(b), 2)]

def queue(s, entries):
    """entries: [keyInt, text] with text a str, or [pair, half] to build one unit of a surrogate pair in the game"""
    for i, (code, txt) in enumerate(entries):
        s.callm2("_ki", "sfield", "Set", [("i32", i), ("i32", code)], static_type="Terraria.Main", static_field="keyInt")
        if isinstance(txt, list):
            s.setstr("Main", "chatText", txt[0])
            sf2reg(s, "Terraria.Main", "chatText"); s.callm2("_h", "reg", "Substring", [("i32", txt[1]), ("i32", 1)], ret="reg")
            s.callm2("_ks", "sfield", "Set", [("i32", i), ("reg", None)], static_type="Terraria.Main", static_field="keyString")
        else:
            s.callm2("_ks", "sfield", "Set", [("i32", i), ("str", txt)], static_type="Terraria.Main", static_field="keyString")
    s.setf("Main", "keyCount", "i32", len(entries))

def from_units(us):
    return b"".join(x.to_bytes(2, "little") for x in us).decode("utf-16-le", "surrogatepass")

def readstr(s, tag):
    s.callm2(tag + ".len", "reg", "get_Length", [], ret="i32"); s.callm2(tag + ".str", "reg", "ToString", [], ret="str")

def step(cases, frame_texts, round_no):
    """one host run: every single-step case, plus frame `round_no` of every frames case"""
    s = base()
    s.setf("Main", "dedServ", "bool", False)
    sets(s, "Terraria.FocusHelper", "IsSelectedApplication", "bool", True)
    for i, c in enumerate(cases):
        t, k = "c%d" % i, c["kind"]
        if k == "frames":
            if round_no >= len(c["frames"]): continue
            qe = c["frames"][round_no]["queue"]
            bound = len(units(frame_texts[i])) + len(qe) + 1
            def raw():
                queue(s, qe)
                s.callm2("_gi", "static", "GetInputText", [("str", frame_texts[i]), ("bool", False)], ret="reg", static_type="Terraria.Main")
            def trimmed():
                raw(); s.callm2("_tr", "static", "TrimUserString", [("reg", None), ("i32", 20)], ret="reg", static_type="Terraria.Utils")
            raw()
            s.gets(t + ".enter", "Terraria.Main", "inputTextEnter", "bool"); s.gets(t + ".escape", "Terraria.Main", "inputTextEscape", "bool")
            s.gets(t + ".keyCount", "Terraria.Main", "keyCount", "i32")
            for name, regen in (("raw", raw), ("out", trimmed)):
                regen(); s.callm2("%s.%s.len" % (t, name), "reg", "get_Length", [], ret="i32")
                for j in range(bound):
                    regen(); s.callm2("_pad", "reg", "PadRight", [("i32", bound)], ret="reg")
                    s.callm2("_ch", "reg", "get_Chars", [("i32", j)], ret="reg")
                    s.callm2("%s.%s.u%d" % (t, name, j), "reg", "GetHashCode", [], ret="i32")
        if round_no: continue
        if k == "trim":
            s.callm2(t + ".r", "static", "TrimUserString", [("str", c["text"]), ("i32", c["n"])], ret="reg", static_type="Terraria.Utils")
            readstr(s, t + ".out")
        elif k == "tags":
            def last():
                s.callm2("_p", "static", "ParseMessage", [("str", c["text"]), ("null", None)], ret="reg", static_type="Terraria.UI.Chat.ChatManager")
                s.callm2("_rv", "reg", "Reverse", []); s.callm2("_l", "reg", "get_Item", [("i32", 0)], ret="reg")
            s.callm2("_p", "static", "ParseMessage", [("str", c["text"]), ("null", None)], ret="reg", static_type="Terraria.UI.Chat.ChatManager")
            s.callm2(t + ".count", "reg", "get_Count", [], ret="i32")
            last(); regf(s, "DeleteWhole"); s.callm2(t + ".deleteWhole", "reg", "ToString", [], ret="str")
            last(); regf(s, "TextOriginal"); readstr(s, t + ".textOriginal")
        elif k in ("submit", "cancel"):
            chest_reg(s, 21); regsetf(s, "name", "str", c["name"])
            s.setstr("Main", "npcChatText", c["npcChatText"]); s.setstr("Main", "defaultChestName", c["defaultChestName"])
            s.setf("Main", "editChest", "bool", True); s.setstr("Main", "blockKey", "")
            s.setf("player", "chest", "i32", c["playerChest"])
            if k == "submit": s.callm2(t + ".call", "static", "RenameChestSubmit", [("player", None)], static_type="Terraria.UI.ChestUI")
            else: s.callm2(t + ".call", "static", "RenameChestCancel", [], static_type="Terraria.UI.ChestUI")
            chest_reg(s, 21); regf(s, "name"); s.callm2(t + ".name", "reg", "ToString", [], ret="str")
            s.gets(t + ".edit", "Terraria.Main", "editChest", "bool")
            gets_str(s, t + ".npc", "Terraria.Main", "npcChatText"); gets_str(s, t + ".block", "Terraria.Main", "blockKey")
            s.setf("player", "chest", "i32", -1)
    res, log = run("text_rules_r%d" % round_no, s)
    return dict(res)

def main():
    cases = json.load(open(sys.argv[1]))
    out = [dict(c) for c in cases]
    texts = {i: c["text"] for i, c in enumerate(cases) if c["kind"] == "frames"}
    rounds = max([len(c["frames"]) for c in cases if c["kind"] == "frames"] + [1])
    for rn in range(rounds):
        r = step(cases, texts, rn)
        for i, c in enumerate(cases):
            t = "c%d" % i
            if c["kind"] == "frames" and rn < len(c["frames"]):
                def us(name):
                    n = r["%s.%s.len" % (t, name)]["ret"]
                    return [r["%s.%s.u%d" % (t, name, j)]["ret"] & 0xFFFF for j in range(n)]
                rawu, outu = us("raw"), us("out")
                fr = dict(rawUnits=rawu, enter=r[t + ".enter"], escape=r[t + ".escape"], keyCountAfter=r[t + ".keyCount"], textUnits=outu)
                try: from_units(outu).encode("utf-8"); fr["text"] = from_units(outu)
                except UnicodeEncodeError: fr["text"] = None          # lone surrogate: see textUnits
                out[i].setdefault("result", []).append(fr)
                texts[i] = from_units(outu)
            if rn: continue
            if c["kind"] == "trim":
                out[i]["result"] = dict(text=r[t + ".out.str"]["ret"], units=r[t + ".out.len"]["ret"])
            elif c["kind"] == "tags":
                out[i]["result"] = dict(count=r[t + ".count"]["ret"], deleteWhole=r[t + ".deleteWhole"]["ret"] == "True",
                                        textOriginal=r[t + ".textOriginal.str"]["ret"], textOriginalUnits=r[t + ".textOriginal.len"]["ret"])
            elif c["kind"] in ("submit", "cancel"):
                out[i]["result"] = dict(name=r[t + ".name"]["ret"], editChest=r[t + ".edit"], npcChatText=r[t + ".npc"], blockKey=r[t + ".block"])
        print("round", rn, "done", flush=True)
    json.dump(out, open(sys.argv[2], "w"), indent=1, ensure_ascii=False)
    print("cases", len(out))

if __name__ == "__main__":
    main()
