#!/usr/bin/env python3
"""Text-rule cases for harness/text_rules.py -> cases/text.json (and cases/text_blind_<seed>.json)"""
import json, os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__))
LANG = json.load(open(os.path.join(HERE, "data", "lang.json")))

def units(s):
    b = s.encode("utf-16-le", "surrogatepass")
    return [int.from_bytes(b[i:i + 2], "little") for i in range(0, len(b), 2)]
def from_units(us): return b"".join(x.to_bytes(2, "little") for x in us).decode("utf-16-le", "surrogatepass")
def q(text):
    """queue entries for committed text: every UTF-16 unit separately (pairs are rebuilt in the game)"""
    out, u, k = [], units(text), 0
    while k < len(u):
        if 0xD800 <= u[k] < 0xDC00 and k + 1 < len(u) and 0xDC00 <= u[k + 1] < 0xE000:
            pair = from_units(u[k:k + 2]); out += [[u[k], [pair, 0]], [u[k + 1], [pair, 1]]]; k += 2
        else:
            out.append([u[k], from_units([u[k]])]); k += 1
    return out
def ctrl(code, text=""): return [code, text]

SAMPLES = ["", "a", "Chest", "ABCDEFGHIJKLMNOPQRST", "ABCDEFGHIJKLMNOPQRSTU", "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmn",
           "Ñandú über Straße ÆØÅ", "Lean测试🙂箱", "测试箱子名字测试箱子名字测试箱子名字测试箱", "ABCDEFGHIJKLMNOPQRS🙂Z",
           "ABCDEFGHIJKLMNOPQR🙂Z", "🙂🙂🙂🙂🙂🙂🙂🙂🙂🙂🙂", "👨‍👩‍👧 family", "🇨🇳🇺🇸🇯🇵🇩🇪🇫🇷🇬🇧", "ééééééééééé",
           "  two  spaces  ", "tab\there", "𝔘𝔫𝔦𝔠𝔬𝔡𝔢 𝔟𝔬𝔩𝔡 𝔱𝔢𝔵𝔱", "日本語のチェスト名前テスト", "한국어상자이름테스트입니다요"]

def dev():
    C = []
    for s in SAMPLES:
        n = len(units(s))
        for lim in sorted({0, 1, 19, 20, 21, max(0, n - 1), n}):
            C.append(dict(kind="trim", text=s, n=lim))
    F = lambda name, text, *frames: C.append(dict(kind="frames", name=name, text=text, frames=[dict(queue=f) for f in frames]))
    F("ascii_append", "Chest", q("a"), q("bc"))
    F("enter", "Chest", [ctrl(13, "\r")])
    F("escape_char", "Chest", [ctrl(27, "\u001b")])
    F("enter_then_text_same_frame", "Chest", q("x") + [ctrl(13, "\r")] + q("y"))
    F("control_chars_dropped", "Chest", [ctrl(9, "\t"), ctrl(8, "\b"), ctrl(31, "\u001f"), ctrl(127, "\u007f"), ctrl(10, "\n")] + q("Z"))
    F("space_and_nbsp", "A", q("  B"))
    F("iso_latin", "", q("Ñandú"), q(" über"), q(" Straße"), q(" ÆØÅ"))
    F("chinese_ime_commit", "Lean", q("测试"), q("箱子"), q("名字测试箱子名字测试"))
    F("emoji_pairs", "", q("🙂"), q("🙂🙂"), q("箱"))
    F("emoji_crossing_20", "ABCDEFGHIJKLMNOPQRS", q("🙂"))
    F("emoji_fits_at_20", "ABCDEFGHIJKLMNOPQR", q("🙂"))
    F("over_limit_typing", "ABCDEFGHIJKLMNOPQRST", q("U"), q("VW"))
    F("long_commit_once", "", q("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmn"))
    F("zwj_family", "Box ", q("👨‍👩‍👧"), q("👨‍👩‍👧"), q("👨‍👩‍👧"))
    F("flags", "", q("🇨🇳🇺🇸🇯🇵🇩🇪🇫🇷🇬🇧"))
    F("combining", "", q("é"), q("éééééééééé"))
    F("lone_high_surrogate", "Box", [[0xD83D, ["🙂", 0]]])
    F("lone_low_surrogate", "Box", [[0xDE42, ["🙂", 1]]])
    F("tag_text_typed", "", q("[i:23]"), q("[g:4]"))
    F("empty_frames", "Chest", [], [])
    for s in ["Chest[i:23]", "[i:23]", "[i:23]x", "[item:3507]", "[i/p81:3507]", "[i/s5:23]", "[I:23]", "[i:0]", "[i:-1]", "[i:6195]",
              "[i:6196]", "[i:2772]", "[i:226]", "[i: 23 ]", "[i:+23]", "[i:abc]", "[i:99999999999]", "[g:4]", "[glyph:25]", "[g:26]",
              "[g:-3]", "[gx:2]", "[gp:2]", "[gn:2]", "[gq:2]", "[c/FF0000:red]", "[n:Name]", "[a:KILL_THE_SUN]", "\\[i:23]",
              "[i:23\\]", "[i:23\\]]", "[i:23][i:24]", "a[[i:23]", "[abcdefghijk:1]", "[i:]", "[i::23]", "[i:23]]", "x[g:1]y[i:2]",
              "[i/p1:23", "Box [i:23] 🙂", "[c/zz:x[i:23]]", "[i:-48]", "[i:-49]", "[i:-100]",
              "[i:-2147483648]", "[i:2147483647]", "[i:2147483648]", "[i:1803]", "[i:6143]", "[i:00023]", "[i:23 ]", "[i:\t23]", "[g:+0]", "[G:3]", "[glyph:]",
              "[i:\u0663]", "[i:٣]", "ab[i:5]", "[i:5]\\", "[i:5\\]x]", "[ab/opts:1]", "[i/:5]", "[i//p1:5]"]:
        C.append(dict(kind="tags", text=s))
    D = LANG["dresserType"][0]["value"]
    for name in ["", "Old Name"]:
        for typed in ["", "New", D, " New ", "Old Name", "ABCDEFGHIJKLMNOPQRST", "Lean测试🙂箱"]:
            for pc in (21, -1, -2):
                C.append(dict(kind="submit", name=name, npcChatText=typed, defaultChestName=D, playerChest=pc))
        C.append(dict(kind="cancel", name=name, npcChatText="typed", defaultChestName=D, playerChest=21))
    return C

def blind(seed):
    rng = random.Random(seed)
    alphabet = list("abcXYZ09 ._-'") + list("éüßÑçø") + list("测试箱子日本한국") + ["🙂", "🎁", "🇯🇵", "é", "👨‍👩‍👧"]
    C = []
    for n in range(80):
        text = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 22)))
        frames = []
        for _ in range(rng.randint(1, 4)):
            f = q("".join(rng.choice(alphabet) for _ in range(rng.randint(0, 8))))
            if rng.random() < 0.15: f.insert(rng.randint(0, len(f)), [rng.choice([9, 13, 27, 127, 31]), {9: "\t", 13: "\r", 27: "\u001b", 127: "\u007f", 31: "\u001f"}])
            frames.append(f)
        for f in frames:
            for e in f:
                if isinstance(e[1], dict): e[1] = e[1][e[0]]
        C.append(dict(kind="frames", name="blind_%d_%02d" % (seed, n), text=text, frames=[dict(queue=f) for f in frames]))
    for n in range(40):
        s = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 25)))
        C.append(dict(kind="trim", text=s, n=rng.randint(0, 22)))
    pieces = ["[", "]", "\\", ":", "/", "i", "item", "g", "gx", "c", "n", "G", "I", "23", "-5", "6143", "26", "25", "+7", " ", "x", "🙂", "p81"]
    for n in range(60):
        s = "".join(rng.choice(pieces) for _ in range(rng.randint(1, 12)))
        if rng.random() < 0.5: s += "[" + rng.choice(["i", "g", "item", "glyph", "gp", "c/FF0000", "q"]) + ":" + rng.choice(["1", "23", "-48", "-49", "30", "abc", "6195"]) + "]"
        C.append(dict(kind="tags", text=s))
    D = LANG["dresserType"][7]["value"]
    for n in range(30):
        typed = rng.choice(["", D, D + " ", "x" * rng.randint(1, 20), "Old", "🙂箱"])
        C.append(dict(kind=rng.choice(["submit", "submit", "cancel"]), name=rng.choice(["", "Old", D]), npcChatText=typed,
                      defaultChestName=D, playerChest=rng.choice([21, 21, -1, -3])))
    return C

if __name__ == "__main__":
    os.makedirs(os.path.join(HERE, "cases"), exist_ok=True)
    if sys.argv[1] == "dev": name, C = "text.json", dev()
    else: name, C = "text_blind_%s.json" % sys.argv[2], blind(int(sys.argv[2]))
    json.dump(C, open(os.path.join(HERE, "cases", name), "w"), ensure_ascii=False, indent=0)
    print(name, len(C))
