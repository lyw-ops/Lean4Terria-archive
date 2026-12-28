"""Guide crafting grid (NewCraftingUI) capture helpers: a client-like asset state in the private host.

Seams (everything else is the real Terraria / ReLogic / FNA code; FNA.dll is the private copy patched by
tools/patch_fna.py so SpriteBatch.End keeps the queued sprites and the scissor setter stays in managed code):
  * Main.Assets: an uninitialized ReLogic AssetRepository whose dictionary holds, under AssetPathHelper.CleanPath(path)
    (computed by ReLogic), a loaded Asset<Texture2D> for every Texture2D XNB under the installed Content/Images
    (work/tex_sizes.json, gg_sizes.py) and a loaded Asset<DynamicSpriteFont> for the five fonts; then the real
    AssetInitializer.LoadFonts / LoadTextures fill FontAssets / TextureAssets from it, as the client's start-up does;
  * Texture2D: uninitialized, Width / Height from the XNB, GraphicsResource.Tag = its content path (no GPU surface);
  * DynamicSpriteFont: built from the XNB like cllib.font (the chat-layout round);
  * GraphicsDevice: uninitialized, RasterizerState = CullCounterClockwise, ScissorRectangle = the backbuffer;
  * SpriteBatch: cllib.recording_spritebatch with that device; SBDUMP reads its spriteInfos in draw order.
"""
import json, os, struct
from cllib import *
import craftlib
from craftlib import sets
decode_extra(craftlib.CStream)

HERE = os.path.dirname(os.path.abspath(__file__))
import cllib

def no_finalize(s):
    """GC.SuppressFinalize(L_REG): an uninitialized FNA GraphicsResource must never reach its finalizer (Dispose on
    null fields); every stand-in stays referenced for the whole run anyway"""
    callstatic_aq(s, "nofin", "System.GC, mscorlib", "SuppressFinalize", [("reg", None)])

_fake_texture = cllib.fake_texture
def fake_texture(s, name, w, h, slot):
    _fake_texture(s, name, w, h, slot)
    unstash(s, slot); no_finalize(s)
cllib.fake_texture = fake_texture
FONTS = [("Fonts/Item_Stack", None), ("Fonts/Mouse_Text", None), ("Fonts/Death_Text", None),
         ("Fonts/Combat_Text", None), ("Fonts/Combat_Crit", None)]
REPO = "ReLogic.Content.AssetRepository, ReLogic"
DICT = "System.Collections.Generic.Dictionary`2[[System.String, mscorlib],[ReLogic.Content.IAsset, ReLogic]], mscorlib"

def sf2reg_aq(s, aq, field): s.b += bytes([68]) + bstr(aq) + bstr(field)

def put_asset(s, path, slot, k):
    """dictionary slot 8 [CleanPath(path)] = asset in `slot`"""
    callstatic_aq(s, "clean", "ReLogic.Content.AssetPathHelper, ReLogic", "CleanPath", [("str", path)], ret="reg"); stash(s, 9)
    unstash(s, 8); callreg(s, "put", "set_Item", [("slot", 9), ("slot", slot)])

def client_assets(s):
    """Main.Assets with every texture and font, then AssetInitializer.LoadFonts / LoadTextures (ImmediateLoad = 2)."""
    s.callstatic("Terraria.Initializers.UILinksInitializer", "Load")     # client start-up: gamepad link points
    uninitreg(s, REPO); stash(s, 6)
    newobj(s, "System.Object, mscorlib"); stash(s, 7); unstash(s, 6); regsetfslot(s, "_requestLock", 7)
    newobj(s, DICT); stash(s, 8); unstash(s, 6); regsetfslot(s, "_assets", 8)
    unstash(s, 6); reg2sf(s, "Terraria.Main", "Assets")
    sizes = json.load(open(os.path.join(HERE, "work", "tex_sizes.json")))
    for k, (path, (w, h)) in enumerate(sorted(sizes.items())):
        fake_texture(s, path, w, h, 60)
        fake_asset(s, ASSET_TEX, 60, 61)
        put_asset(s, path, 61, k)
    fonts = {}
    for path, _ in FONTS:
        fonts[path] = font(s, path, os.path.join(XNB.CONTENT, path + ".xnb"), 3)
        fake_asset(s, ASSET_FONT, 3, 4); put_asset(s, path, 4, 0)
    # the client constructs Main._achievementAdvisor in its Main() constructor; LoadTextures ends with its LoadContent
    newobj(s, "Terraria.UI.AchievementAdvisor, TerrariaServer"); stash(s, 5)
    sf2reg(s, "Terraria.Main", "instance"); regsetfslot(s, "_achievementAdvisor", 5)
    s.callm2("loadfonts", "static", "LoadFonts", [("i32", 2)], static_type="Terraria.Initializers.AssetInitializer")
    s.callm2("loadtex", "static", "LoadTextures", [("i32", 2)], static_type="Terraria.Initializers.AssetInitializer")
    return sizes, fonts

def device_spritebatch(s, width, height, slot=10):
    """the recording SpriteBatch (slot) with a stand-in GraphicsDevice (slot + 6)"""
    recording_spritebatch(s, slot)
    unstash(s, slot); no_finalize(s)
    uninitreg(s, "Microsoft.Xna.Framework.Graphics.GraphicsDevice, FNA"); no_finalize(s); stash(s, slot + 6)
    sf2reg_aq(s, "Microsoft.Xna.Framework.Graphics.RasterizerState, FNA", "CullCounterClockwise"); stash(s, slot + 7)
    unstash(s, slot + 6); regsetfslot(s, "<RasterizerState>k__BackingField", slot + 7)
    newobj(s, "System.Object, mscorlib"); stash(s, slot + 9); unstash(s, slot + 6); regsetfslot(s, "resourcesLock", slot + 9)
    newobj(s, "System.Collections.Generic.List`1[[System.Runtime.InteropServices.GCHandle, mscorlib]], mscorlib"); stash(s, slot + 9)
    unstash(s, slot + 6); regsetfslot(s, "resources", slot + 9)
    scissor(s, 0, 0, width, height, slot)
    unstash(s, slot); callreg(s, "setdev", "set_GraphicsDevice", [("slot", slot + 6)])   # GraphicsResource.GraphicsDevice
    unstash(s, slot); regsetf(s, "sortMode", "i32", 0)
    unstash(s, slot); reg2sf(s, "Terraria.Main", "spriteBatch")

def scissor(s, x, y, w, h, slot=10):
    newobj(s, "Microsoft.Xna.Framework.Rectangle, FNA", [("i32", x), ("i32", y), ("i32", w), ("i32", h)]); stash(s, slot + 8)
    unstash(s, slot + 6); regsetfslot(s, "INTERNAL_scissorRectangle", slot + 8)

def game_time(s):
    newobj(s, "Microsoft.Xna.Framework.GameTime, FNA"); reg2sf(s, "Terraria.Main", "gameTimeCache")

def ui_zoom2(s, width, height, scale, mouse=(0, 0)):
    """the desktop's UI layer state: PlayerInput._original* = the real backbuffer and mouse, Main.UIScale = scale (the
    real setter: clamps to UIScaleMax, sets _uiScaleUsed and _uiScaleMatrix), then the real PlayerInput.SetZoom_UI()"""
    for f, v in (("_originalScreenWidth", width), ("_originalScreenHeight", height), ("_originalMouseX", mouse[0]),
                 ("_originalMouseY", mouse[1]), ("_originalLastMouseX", mouse[0]), ("_originalLastMouseY", mouse[1])):
        sets(s, "Terraria.GameInput.PlayerInput", f, "i32", v)
    s.setf("Main", "screenWidth", "i32", width); s.setf("Main", "screenHeight", "i32", height)
    s.callm2("uiscale", "static", "set_UIScale", [("f32", scale)], static_type="Terraria.Main")
    s.callm2("zoom", "static", "SetZoom_UI", [], static_type="Terraria.GameInput.PlayerInput")
