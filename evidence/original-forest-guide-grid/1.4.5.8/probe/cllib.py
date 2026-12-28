"""Chat-layout capture helpers: GPU-free stand-ins for the objects the chat panel draws with, built in the private host
from the read-only Content XNBs, and a recording FNA SpriteBatch.

Seams (everything else is the real Terraria / ReLogic / FNA code):
  * Texture2D: FormatterServices.GetUninitializedObject(Texture2D) with Width / Height / Tag (its asset path) set (no GPU surface);
  * Asset<T>: an uninitialized ReLogic Asset<T> with Value and State = Loaded (what AssetRepository.Request would hand
    back once loaded); stored into TextureAssets / FontAssets / BasicNPCPortrait._image;
  * DynamicSpriteFont: built with its own constructor, FontPage constructor and SetPages from the XNB's spacing,
    line spacing, default character and every page's glyph / padding / character / kerning lists (what
    DynamicSpriteFontReader.Read does), the page textures being the stand-in Texture2D;
  * SpriteBatch: an uninitialized FNA SpriteBatch with beginCalled = true, sortMode = Texture and empty sprite arrays:
    every SpriteBatch.Draw runs FNA's own Draw overload and PushSprite, which stores the sprite's parameters in
    spriteInfos / textureInfo; nothing is flushed (End is never reached on the chat path with portraits as images).
"""
import struct
from gclib import *                       # guide-dialogue / crafting fixture: build, hover, player_reg, regf, regval, sf2reg ...
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "tools"))
import xnb as XNB                         # tools/xnb.py (read-only XNB parser)
from minelib import FMT

AK2 = {"bool": 0, "i32": 1, "f32": 2, "null": 9, "str": 11, "reg": 12, "slot": 14, "char": 15}
RK2 = {None: 255, "bool": 0, "i32": 1, "f32": 2, "str": 7, "reg": 20}

def _args(args):
    b = bytes([len(args)])
    for k, v in args:
        b += bytes([AK2[k]])
        if k == "bool": b += struct.pack("<?", v)
        elif k == "i32": b += struct.pack("<i", v)
        elif k == "f32": b += struct.pack("<f", v)
        elif k == "str": b += bstr(v)
        elif k == "slot": b += bytes([v])
        elif k == "char": b += struct.pack("<H", ord(v))
    return b

def newobj(s, aq, args=()):
    """op 87: L_REG = new T(args) (any constructor, by reflection; arrays: (\"i32\", n))"""
    s.b += bytes([87]) + bstr(aq) + _args(args)

def stash(s, k): s.b += bytes([88, k])
def unstash(s, k): s.b += bytes([89, k])
def regsetfslot(s, field, k): s.b += bytes([91]) + bstr(field) + bytes([k])
def arrsetslot(s, idx, k): s.b += bytes([92]) + struct.pack("<i", idx) + bytes([k])
def uninitreg(s, aq): s.b += bytes([93]) + bstr(aq)
def listadd_rect(s, r): s.b += bytes([90, 0]) + struct.pack("<iiii", *r)
def listadd_char(s, c): s.b += bytes([90, 1]) + struct.pack("<H", ord(c))
def listadd_vec3_bits(s, v): s.b += bytes([90, 2]) + struct.pack("<III", *v)

def callreg(s, tag, name, args=(), ret=None):
    """CALLM on L_REG with the extended argument kinds (slot, char)"""
    s.b += bytes([52, 10]) + bstr(name) + _args(args) + bytes([RK2[ret]])
    s.plan.append((tag, ("callm2", ret, sum(1 for k, _ in args if k == "i32"))))

def callstatic_aq(s, tag, aq, name, args=(), ret=None):
    """CALLM on a static method of any assembly (aq = assembly-qualified type name)"""
    s.b += bytes([52, 2]) + bstr(aq) + bstr(name) + _args(args) + bytes([RK2[ret]])
    s.plan.append((tag, ("callm2", ret, sum(1 for k, _ in args if k == "i32"))))

def sbdump(s, tag):
    s.b += bytes([94]); s.plan.append((tag, ("sbdump",)))

TEX = "Microsoft.Xna.Framework.Graphics.Texture2D, FNA"
ASSET_TEX = "ReLogic.Content.Asset`1[[Microsoft.Xna.Framework.Graphics.Texture2D, FNA]], ReLogic"
ASSET_FONT = "ReLogic.Content.Asset`1[[ReLogic.Graphics.DynamicSpriteFont, ReLogic]], ReLogic"
FONT = "ReLogic.Graphics.DynamicSpriteFont, ReLogic"

def fake_texture(s, name, w, h, slot):
    uninitreg(s, TEX)
    regsetf(s, "<Width>k__BackingField", "i32", w); regsetf(s, "<Height>k__BackingField", "i32", h)
    callreg(s, "settag." + name, "set_Tag", [("str", name)])          # GraphicsResource.Tag (Texture.set_Name needs FNA3D)
    stash(s, slot)

def fake_asset(s, aq, value_slot, slot):
    uninitreg(s, aq)
    regsetfslot(s, "<Value>k__BackingField", value_slot)
    regsetf(s, "<State>k__BackingField", "i32", 2)          # AssetState.Loaded
    stash(s, slot)

def font(s, name, path, slot, scratch=20):
    """DynamicSpriteFontReader.Read, with stand-in page textures"""
    f = XNB.read_font(path)
    sp = struct.unpack("<f", struct.pack("<I", f["spacing_bits"]))[0]
    newobj(s, FONT, [("f32", sp), ("i32", f["line_spacing"]), ("char", f["default"])]); stash(s, slot)
    newobj(s, "ReLogic.Graphics.FontPage[], ReLogic", [("i32", len(f["pages"]))]); stash(s, scratch)
    LR = "System.Collections.Generic.List`1[[Microsoft.Xna.Framework.Rectangle, FNA]], mscorlib"
    LC = "System.Collections.Generic.List`1[[System.Char, mscorlib]], mscorlib"
    LV = "System.Collections.Generic.List`1[[Microsoft.Xna.Framework.Vector3, FNA]], mscorlib"
    for i, pg in enumerate(f["pages"]):
        t = pg["texture"]
        fake_texture(s, "%s.page%d" % (name, i), t["width"], t["height"], scratch + 1)
        newobj(s, LR); [listadd_rect(s, r) for r in pg["glyphs"]]; stash(s, scratch + 2)
        newobj(s, LR); [listadd_rect(s, r) for r in pg["padding"]]; stash(s, scratch + 3)
        newobj(s, LC); [listadd_char(s, c) for c in pg["chars"]]; stash(s, scratch + 4)
        newobj(s, LV); [listadd_vec3_bits(s, v) for v in pg["kerning"]]; stash(s, scratch + 5)
        newobj(s, "ReLogic.Graphics.FontPage, ReLogic", [("slot", scratch + k) for k in (1, 2, 3, 4, 5)]); stash(s, scratch + 6)
        unstash(s, scratch); arrsetslot(s, i, scratch + 6)
    unstash(s, slot); callreg(s, "setpages." + name, "SetPages", [("slot", scratch)])
    return f

def recording_spritebatch(s, slot, capacity=32768):
    uninitreg(s, "Microsoft.Xna.Framework.Graphics.SpriteBatch, FNA"); stash(s, slot)
    newobj(s, "Microsoft.Xna.Framework.Graphics.SpriteBatch+SpriteInfo[], FNA", [("i32", capacity)]); stash(s, slot + 1)
    newobj(s, "Microsoft.Xna.Framework.Graphics.Texture2D[], FNA", [("i32", capacity)]); stash(s, slot + 2)
    newobj(s, "System.IntPtr[], mscorlib", [("i32", capacity)]); stash(s, slot + 3)
    newobj(s, "Microsoft.Xna.Framework.Graphics.SpriteBatch+VertexPositionColorTexture4[], FNA", [("i32", capacity)]); stash(s, slot + 4)
    unstash(s, slot)
    regsetfslot(s, "spriteInfos", slot + 1); regsetfslot(s, "textureInfo", slot + 2); regsetfslot(s, "sortedSpriteInfos", slot + 3)
    regsetfslot(s, "vertexInfo", slot + 4)        # PushSprite compares numSprites with vertexInfo.Length (capacity only)
    regsetf(s, "beginCalled", "bool", True); regsetf(s, "sortMode", "i32", 2); regsetf(s, "numSprites", "i32", 0)

def reset_spritebatch(s, slot):
    unstash(s, slot); regsetf(s, "numSprites", "i32", 0)

def decode_extra(stream_cls):
    """wrap a stream class so that its decode also understands ("sbdump",) entries"""
    base_decode = stream_cls.decode
    def decode(self, data):
        out, p = [], 0
        plan = self.plan
        i = 0
        chunk = []
        def flush_chunk(p):
            if not chunk: return p
            sub = stream_cls.__new__(stream_cls); sub.__dict__.update(self.__dict__); sub.plan = list(chunk)
            q = _size(sub, data, p)
            out.extend(base_decode(sub, data[p:p + q])); chunk.clear(); return p + q
        for tag, fmt in plan:
            if isinstance(fmt, tuple) and fmt[0] == "sbdump":
                p = flush_chunk(p)
                n = struct.unpack_from("<i", data, p)[0]; p += 4; sprites = []
                for _ in range(n):
                    nm, p = _rstr(data, p)
                    vals = struct.unpack_from("<13fIi", data, p); p += 13 * 4 + 8
                    sprites.append(dict(tex=nm, f=[struct.unpack("<I", struct.pack("<f", x))[0] for x in vals[:13]],
                                        color=vals[13], effects=vals[14]))
                out.append((tag, sprites))
            else:
                chunk.append((tag, fmt))
        flush_chunk(p)
        return out
    stream_cls.decode = decode

def _rstr(data, p):
    n = sh = 0
    while True:
        b = data[p]; p += 1; n |= (b & 0x7F) << sh; sh += 7
        if not b & 0x80: break
    return data[p:p + n].decode("utf-8"), p + n

def _size(sub, data, p):
    """bytes the plan entries of `sub` occupy from p (callm2 / str / arr / plain struct entries)"""
    q = p
    for tag, fmt in sub.plan:
        if isinstance(fmt, tuple) and fmt[0] == "callm2":
            ret, nback = fmt[1], fmt[2]
            if ret == "str": _, q = _rstr(data, q)
            elif ret in ("reg", "player", None): pass
            else: q += struct.calcsize(FMT[ret])
            q += 4 * nback
        elif isinstance(fmt, tuple) and fmt[0] == "str":
            _, q = _rstr(data, q)
        elif isinstance(fmt, tuple) and fmt[0] == "arr":
            n = struct.unpack_from("<i", data, q)[0]; q += 4 + n * (1 if fmt[1] == "bool" else 4)
        elif isinstance(fmt, tuple):
            raise ValueError("cllib: unsupported plan entry %r" % (fmt,))
        else:
            q += struct.calcsize(fmt)
    return q - p

PORTRAITS = {22: ["Images/TownNPCs/Portraits/Portrait_Guide_shimmer", "Images/TownNPCs/Portraits/Portrait_Guide"],
             37: ["Images/TownNPCs/Portraits/Portrait_OldMan_shimmer", "Images/TownNPCs/Portraits/Portrait_OldMan"]}

def texture_asset(s, path, slot):
    """a stand-in Texture2D (Tag = path, size from the XNB) wrapped in a loaded Asset<Texture2D>, left in slot"""
    t = XNB.read_texture(os.path.join(XNB.CONTENT, path + ".xnb"))
    fake_texture(s, path, t["width"], t["height"], 60)
    fake_asset(s, ASSET_TEX, 60, slot)
    return t

REPO_TEXTURES = ["Images/Chat_Back", "Images/TownNPCs/Portraits/Portrait_Window", "Images/UI/UI_quickicon1"] + \
    [p for ps in PORTRAITS.values() for p in ps]

def chat_assets(s):
    """Main.Assets: an uninitialized ReLogic AssetRepository (_requestLock, _assets) whose dictionary holds a loaded
    stand-in Asset<Texture2D> for every texture the chat panel requests, under AssetPathHelper.CleanPath(path); any
    other request would go to the (absent) loaders and fail. TextureAssets.ChatBack / NpcPortraitBackground and
    FontAssets.MouseText / ItemStack are set to the same assets, as AssetInitializer does."""
    s.callstatic("Terraria.Initializers.UILinksInitializer", "Load")     # client start-up: gamepad link points (SetPosition)
    uninitreg(s, "ReLogic.Content.AssetRepository, ReLogic"); stash(s, 6)
    newobj(s, "System.Object, mscorlib"); stash(s, 7); unstash(s, 6); regsetfslot(s, "_requestLock", 7)
    newobj(s, "System.Collections.Generic.Dictionary`2[[System.String, mscorlib],[ReLogic.Content.IAsset, ReLogic]], mscorlib"); stash(s, 8)
    unstash(s, 6); regsetfslot(s, "_assets", 8)
    unstash(s, 6); reg2sf(s, "Terraria.Main", "Assets")
    sizes = {}
    for k, path in enumerate(REPO_TEXTURES):
        sizes[path] = texture_asset(s, path, 30 + k)
        # the key Request looks up: AssetPathHelper.CleanPath(path), computed by ReLogic itself
        callstatic_aq(s, "clean%d" % k, "ReLogic.Content.AssetPathHelper, ReLogic", "CleanPath", [("str", path)], ret="reg"); stash(s, 9)
        callstatic_aq(s, "cleanstr%d" % k, "ReLogic.Content.AssetPathHelper, ReLogic", "CleanPath", [("str", path)], ret="str")
        unstash(s, 8); callreg(s, "put%d" % k, "set_Item", [("slot", 9), ("slot", 30 + k)])
    for path, field in (("Images/Chat_Back", "ChatBack"), ("Images/TownNPCs/Portraits/Portrait_Window", "NpcPortraitBackground")):
        unstash(s, 30 + REPO_TEXTURES.index(path)); reg2sf(s, "Terraria.GameContent.TextureAssets", field)
    fonts = {}
    for path, field in (("Fonts/Mouse_Text", "MouseText"), ("Fonts/Item_Stack", "ItemStack")):
        fonts[path] = font(s, path, os.path.join(XNB.CONTENT, path + ".xnb"), 3)
        fake_asset(s, ASSET_FONT, 3, 4); unstash(s, 4); reg2sf(s, "Terraria.GameContent.FontAssets", field)
    return sizes, fonts

def ui_zoom(s, width, height, scale, mouse=(0, 0)):
    """the desktop's UI layer state: PlayerInput._original* = the real backbuffer and mouse, Main._uiScaleUsed (what
    Main.UIScale's setter leaves after clamping to UIScaleMax), then the real PlayerInput.SetZoom_UI()"""
    for f, v in (("_originalScreenWidth", width), ("_originalScreenHeight", height), ("_originalMouseX", mouse[0]),
                 ("_originalMouseY", mouse[1]), ("_originalLastMouseX", mouse[0]), ("_originalLastMouseY", mouse[1])):
        sets(s, "Terraria.GameInput.PlayerInput", f, "i32", v)
    s.setf("Main", "_uiScaleUsed", "f32", scale)
    s.callm2("zoom", "static", "SetZoom_UI", [], static_type="Terraria.GameInput.PlayerInput")
