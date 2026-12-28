#!/usr/bin/env python3
"""Read the original XNBs the rename keyboard uses (read-only Steam install). LZX-compressed XNB v5 frames are wrapped
in an in-memory single-file cabinet (like native/desktop.c) and inflated by the system libarchive (bsdtar).
-> data/assets.json (texture sizes, font header, glyph metrics of the characters the keyboard draws),
   data/font_death_text.json (Death_Text kerning for every character in all pages)"""
import json, os, struct, subprocess, tempfile, sys
CONTENT = os.path.expanduser("~/Library/Application Support/Steam/steamapps/common/Terraria/Terraria.app/Contents/Resources/Content")
HERE = os.path.dirname(os.path.abspath(__file__))
SCRATCH = os.environ.get("XNB_SCRATCH") or tempfile.mkdtemp()

def lzx_to_cab(data, expected):
    frames, out = [], bytearray()
    p = 0; expanded = 0
    while p + 2 <= len(data) and expanded < expected:
        explicit = data[p] == 255
        hdr = 5 if explicit else 2
        plain = struct.unpack(">H", data[p + 1:p + 3])[0] if explicit else 32768
        packed = struct.unpack(">H", data[p + hdr - 2:p + hdr])[0]
        frames.append((data[p + hdr:p + hdr + packed], plain)); expanded += plain; p += hdr + packed
    start = 36 + 8 + 22
    body = b"".join(struct.pack("<IHH", 0, len(f), pl) + f for f, pl in frames)
    cab = bytearray(start) + body
    cab[0:4] = b"MSCF"; struct.pack_into("<I", cab, 8, len(cab)); struct.pack_into("<I", cab, 16, 44)
    cab[24], cab[25] = 3, 1; struct.pack_into("<HH", cab, 26, 1, 1)
    struct.pack_into("<IHH", cab, 36, start, len(frames), (16 << 8) | 3)
    struct.pack_into("<I", cab, 44, expected); cab[44 + 16:44 + 22] = b"entry\0"
    return bytes(cab)

def read_xnb(rel):
    raw = open(os.path.join(CONTENT, rel + ".xnb"), "rb").read()
    assert raw[:3] == b"XNB"
    flags = raw[5]
    if flags & 0x80:
        expected = struct.unpack("<I", raw[10:14])[0]
        cab = os.path.join(SCRATCH, os.path.basename(rel) + ".cab")
        open(cab, "wb").write(lzx_to_cab(raw[14:], expected))
        data = subprocess.run(["/usr/bin/tar", "-xOf", cab], capture_output=True, check=True).stdout
        assert len(data) == expected, (rel, len(data), expected)
        return data, flags
    return raw[10:], flags

def r7(d, p):
    v = s = 0
    while True:
        b = d[p]; p += 1; v |= (b & 127) << s; s += 7
        if b < 128: return v, p
def rstr(d, p):
    n, p = r7(d, p); return d[p:p + n].decode("utf-8"), p + n
def readers(d):
    n, p = r7(d, 0); names = []
    for _ in range(n):
        s, p = rstr(d, p); names.append(s); p += 4
    shared, p = r7(d, p)
    return names, p

def texture(rel):
    d, flags = read_xnb(rel)
    names, p = readers(d); idx, p = r7(d, p)
    fmt, w, h, mips = struct.unpack_from("<iIII", d, p)
    return dict(xnb=rel + ".xnb", reader=names[idx - 1].split(",")[0], surfaceFormat=fmt, width=w, height=h, mipCount=mips,
                compressed=bool(flags & 0x80))

def utf8char(d, p):
    b = d[p]; n = 1 if b < 0x80 else 2 if b < 0xE0 else 3 if b < 0xF0 else 4
    return d[p:p + n].decode("utf-8"), p + n

def font(rel):
    d, flags = read_xnb(rel)
    names, p = readers(d); idx, p = r7(d, p)
    spacing, line = struct.unpack_from("<fi", d, p); p += 8
    default, p = utf8char(d, p)
    pages = struct.unpack_from("<i", d, p)[0]; p += 4
    glyphs = {}
    for _ in range(pages):
        tr, p = r7(d, p); fmt, w, h, mips = struct.unpack_from("<iIII", d, p); p += 16
        for _ in range(mips):
            size = struct.unpack_from("<I", d, p)[0]; p += 4 + size
        tr, p = r7(d, p); n = struct.unpack_from("<i", d, p)[0]; p += 4
        rects = [struct.unpack_from("<iiii", d, p + 16 * i) for i in range(n)]; p += 16 * n
        tr, p = r7(d, p); n2 = struct.unpack_from("<i", d, p)[0]; p += 4
        crops = [struct.unpack_from("<iiii", d, p + 16 * i) for i in range(n2)]; p += 16 * n2
        tr, p = r7(d, p); n3 = struct.unpack_from("<i", d, p)[0]; p += 4
        chars = []
        for _ in range(n3):
            c, p = utf8char(d, p); chars.append(c)
        tr, p = r7(d, p); n4 = struct.unpack_from("<i", d, p)[0]; p += 4
        kern = [struct.unpack_from("<fff", d, p + 12 * i) for i in range(n4)]; p += 12 * n4
        for c, k, cr in zip(chars, kern, crops):
            glyphs[c] = dict(left=k[0], width=k[1], right=k[2], paddingHeight=cr[3])
    return dict(xnb=rel + ".xnb", spacing=spacing, lineSpacing=line, defaultCharacter=default, pages=pages, glyphCount=len(glyphs)), glyphs

def measure(f, glyphs, text):
    """ReLogic DynamicSpriteFont.MeasureString X (single line), float32 steps"""
    f32 = lambda v: struct.unpack("<f", struct.pack("<f", v))[0]
    x = f32(0); pending = f32(0); first = True
    for c in text:
        g = glyphs.get(c) or glyphs[f["defaultCharacter"]]
        left = f32(g["left"])
        if first: left = max(left, f32(0))
        else: x = f32(x + f32(f32(f["spacing"]) + pending))
        x = f32(x + f32(left + f32(g["width"])))
        pending = f32(g["right"]); first = False
    return float(f32(x + max(pending, f32(0))))

if __name__ == "__main__":
    out = {"textures": {k: texture(k) for k in ["Images/UI/VK_Shift", "Images/UI/VK_Backspace", "Images/UI/PanelBackground", "Images/UI/PanelBorder"]}}
    death, dg = font("Fonts/Death_Text"); mouse, mg = font("Fonts/Mouse_Text")
    out["fonts"] = {"DeathText": death, "MouseText": mouse}
    labels = list("1234567890qwertyuiopasdfghjkl'zxcvbnm,.?") + list("1234567890QWERTYUIOPASDFGHJKL'ZXCVBNM,.?") + \
        list('1234567890!@#$%^&*()-_+=/\\{}[]<>;:"`|~£¥') + ["@%", "Space", "Save", "Cancel", "Restore", "Enter new name:", "WWWWWWWWWWWWWWWWWWWW", "Chest", "测试箱子"]
    out["measure_DeathText"] = {s: measure(death, dg, s) for s in labels}
    out["sounds"] = {i: "Sounds/%s.xnb" % n for i, n in ((10, "Menu_Open"), (11, "Menu_Close"), (12, "Menu_Tick"))}
    json.dump(out, open(os.path.join(HERE, "data", "assets.json"), "w"), indent=1, ensure_ascii=False)
    json.dump({"font": death, "glyphs": dg}, open(os.path.join(HERE, "data", "font_death_text.json"), "w"), ensure_ascii=False)
    print(json.dumps(out["textures"], indent=0)); print(death, mouse)
    print({k: out["measure_DeathText"][k] for k in ["Save", "Cancel", "Space", "@%", "Restore", "Enter new name:", "WWWWWWWWWWWWWWWWWWWW", "W", "M", "测试箱子"]})
