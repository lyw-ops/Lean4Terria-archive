#!/usr/bin/env python3
"""Read-only parser for the Terraria 1.4.5.8 Content XNB files the chat panel draws with.

LZX expansion is the same as tools/xnb_size.py (the XNB's 32 KiB LZX frames wrapped in an in-memory single-file
cabinet and expanded by the system libarchive). Parsed:
  * Texture2D (Microsoft.Xna.Framework.Content.Texture2DReader): surface format, width, height (pixel data skipped);
  * ReLogic DynamicSpriteFont (ReLogic.Graphics.DynamicSpriteFontReader.Read): float characterSpacing, int lineSpacing,
    char defaultCharacter, int pageCount, per page: Texture2D, List<Rectangle> glyphs, List<Rectangle> padding,
    List<char> characters, List<Vector3> kerning (value-type list elements are raw, a reference element is a 7-bit
    type id, 0 for null).
usage: xnb.py FILE.xnb ...      (prints a summary)"""
import os, sys, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
CONTENT = os.path.join(os.environ.get("TERRARIA_APP", os.path.expanduser(
    "~/Library/Application Support/Steam/steamapps/common/Terraria/Terraria.app")), "Contents", "Resources", "Content")

def _expand(data, expected):
    import importlib.util
    spec = importlib.util.spec_from_file_location("xnb_size_mod", os.path.join(os.path.dirname(__file__), "xnb_size.py"))
    src = open(spec.origin).read().split("for name in sys.argv[1:]:")[0]      # the module without its CLI loop
    ns = {"__name__": "xnb_size_lib"}
    exec(compile(src, spec.origin, "exec"), ns)
    return ns["expand"](data, expected)

class R:
    def __init__(self, b): self.b, self.p = b, 0
    def u8(self): v = self.b[self.p]; self.p += 1; return v
    def i32(self): v = struct.unpack_from("<i", self.b, self.p)[0]; self.p += 4; return v
    def f32(self): v = struct.unpack_from("<f", self.b, self.p)[0]; self.p += 4; return v
    def bits(self): v = struct.unpack_from("<I", self.b, self.p)[0]; self.p += 4; return v
    def var(self):
        v = s = 0
        while True:
            c = self.u8(); v |= (c & 127) << s; s += 7
            if c < 128: return v
    def string(self):
        n = self.var(); v = self.b[self.p:self.p + n].decode("utf-8"); self.p += n; return v
    def char(self):
        """BinaryReader.ReadChar with UTF-8: one code point"""
        c = self.b[self.p]
        n = 1 if c < 0x80 else 2 if c < 0xE0 else 3 if c < 0xF0 else 4
        v = self.b[self.p:self.p + n].decode("utf-8"); self.p += n; return v

def load(path):
    raw = open(path, "rb").read()
    assert raw[:3] == b"XNB", path
    flags = raw[5]
    if flags & 0x80:
        body = _expand(raw[14:], struct.unpack_from("<I", raw, 10)[0])
    else:
        body = raw[10:]
    r = R(body)
    readers = [(r.string(), r.i32()) for _ in range(r.var())]
    shared = r.var()
    assert shared == 0, shared
    return r, [n.split(",")[0] for n, _ in readers]

def texture(r, readers):
    tid = r.var()
    if tid == 0: return None
    assert "Texture2DReader" in readers[tid - 1], readers[tid - 1]
    fmt, w, h, levels = r.i32(), r.i32(), r.i32(), r.i32()
    for _ in range(levels):
        n = r.i32(); r.p += n
    return dict(format=fmt, width=w, height=h)

def read_texture(path):
    r, readers = load(path)
    return texture(r, readers)

def read_font(path):
    r, readers = load(path)
    tid = r.var()
    assert "DynamicSpriteFontReader" in readers[tid - 1], readers
    spacing_bits = r.bits(); line = r.i32(); default = r.char()
    pages = []
    for _ in range(r.i32()):
        tex = texture(r, readers)
        def lst(kind):
            t = r.var(); assert "ListReader" in readers[t - 1], readers[t - 1]
            n = r.i32(); out = []
            for _ in range(n):
                if kind == "rect": out.append((r.i32(), r.i32(), r.i32(), r.i32()))
                elif kind == "char": out.append(r.char())
                else: out.append((r.bits(), r.bits(), r.bits()))
            return out
        glyphs, padding, chars, kerning = lst("rect"), lst("rect"), lst("char"), lst("vec3")
        assert len(glyphs) == len(padding) == len(chars) == len(kerning)
        pages.append(dict(texture=tex, glyphs=glyphs, padding=padding, chars=chars, kerning=kerning))
    assert r.p == len(r.b), (r.p, len(r.b))
    return dict(spacing_bits=spacing_bits, line_spacing=line, default=default, pages=pages)

if __name__ == "__main__":
    for f in sys.argv[1:]:
        p = f if os.path.isabs(f) else os.path.join(CONTENT, f)
        r, readers = load(p)
        if any("DynamicSpriteFontReader" in x for x in readers):
            fo = read_font(p)
            sp = struct.unpack("<f", struct.pack("<I", fo["spacing_bits"]))[0]
            print(f, "font: spacing", sp, "lineSpacing", fo["line_spacing"], "default", repr(fo["default"]), "pages", len(fo["pages"]),
                  "glyphs", sum(len(x["chars"]) for x in fo["pages"]), "page textures", [(x["texture"] or {}).get("width") for x in fo["pages"]][:4])
        else:
            print(f, "texture", read_texture(p))
