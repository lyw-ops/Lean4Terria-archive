"""Build UIElement trees inside the original (host_ui) and read their computed dimensions.
Root UIState parked in Player.IOLock (static object), the element under construction in
Main.CurrentInputTextTakerOverride (static object; call-arg kind 14)."""
import os, struct
os.environ["PROBE_HOST"] = "host_ui"
from sortlib import *
from plrlib import AK
AK["slot"] = 14
UIE = "Terraria.UI.UIElement"

def regsetf32(s, field, v): s.b += bytes([81]) + bstr(field) + struct.pack("<f", v)
def regsetsd(s, field, px, pc=0.0): s.b += bytes([82]) + bstr(field) + struct.pack("<ff", px, pc)
def root_reg(s): sf2reg(s, "Terraria.Player", "IOLock")
def slot_reg(s): sf2reg(s, "Terraria.Main", "CurrentInputTextTakerOverride")
def path_reg(s, path):
    root_reg(s)
    for i in path:
        regf(s, "Elements"); s.callm2("_e", "reg", "get_Item", [("i32", i)], ret="reg")

def f32(v): return struct.unpack("<f", struct.pack("<f", v))[0]

def new_root(s, width, height):
    """stand-in for UserInterface.GetDimensions(): a UIElement at (0, 0) sized OriginalScreenSize / UIScale"""
    s.setf("Main", "_uiScaleUsed", "f32", 1.0)        # UserInterface.GetDimensions of the (empty) active instance stays finite
    s.newinto(UIE, "player", "IOLock")
    for f, v in (("Width", width), ("MaxWidth", width), ("Height", height), ("MaxHeight", height)):
        root_reg(s); regsetsd(s, f, v, 0.0)

def add_state(s, parent_path, top_pixels):
    """the UIVirtualKeyboard itself: a UIState (100% x 100%) whose Top.Pixels is _lastOffsetDown"""
    s.newinto("Terraria.UI.UIState", "Main", "CurrentInputTextTakerOverride")
    slot_reg(s); regsetsd(s, "Top", top_pixels, 0.0)
    path_reg(s, parent_path); s.callm2("_ap", "reg", "Append", [("slot", None)])

def add(s, parent_path, style):
    """create a UIElement, set its style, append it under parent_path"""
    s.newinto(UIE, "Main", "CurrentInputTextTakerOverride")
    slot_reg(s)
    for f in ("Left", "Top", "Width", "Height", "MinWidth", "MinHeight", "MaxWidth", "MaxHeight"):
        if f in style: regsetsd(s, f, *style[f])
    for f in ("HAlign", "VAlign", "PaddingLeft", "PaddingRight", "PaddingTop", "PaddingBottom"):
        if f in style: regsetf32(s, f, style[f])
    if "IgnoresMouseInteraction" in style: regsetf(s, "IgnoresMouseInteraction", "bool", style["IgnoresMouseInteraction"])
    path_reg(s, parent_path); s.callm2("_ap", "reg", "Append", [("slot", None)])

def read_dims(s, tag, path):
    for which, method in (("_dimensions", "GetDimensions"), ("_innerDimensions", "GetInnerDimensions")):
        for f in ("X", "Y", "Width", "Height"):
            path_reg(s, path); s.callm2("_d", "reg", method, [], ret="reg"); regf(s, f)
            s.callm2("%s.%s.%s" % (tag, which, f), "reg", "GetHashCode", [], ret="i32")     # Single.GetHashCode = raw bits (0 for +-0)

def get_dims(r, tag):
    bits = lambda v: struct.unpack("<f", struct.pack("<i", v))[0]
    out = {w: [bits(r["%s.%s.%s" % (tag, w, f)]["ret"]) for f in ("X", "Y", "Width", "Height")] for w in ("_dimensions", "_innerDimensions")}
    out.update({w + "Bits": [r["%s.%s.%s" % (tag, w, f)]["ret"] & 0xFFFFFFFF for f in ("X", "Y", "Width", "Height")]
                for w in ("_dimensions", "_innerDimensions")})
    return out
