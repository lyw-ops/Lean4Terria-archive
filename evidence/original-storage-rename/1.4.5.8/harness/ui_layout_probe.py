#!/usr/bin/env python3
"""UIVirtualKeyboard (context 2) layout computed by the original UIElement.Recalculate (host_ui).
The element tree mirrors the constructor / BuildSpaceBarArea / DrawSelf IL with plain UIElements: UIPanel padding 12,
UITextPanel / UITextBox / UIText minimum sizes as SetText computes them from Fonts/Death_Text (MeasureString), UIImage
sizes from the XNB textures. One host run lays out every configuration and reads the float bits of _dimensions and
_innerDimensions of every element. -> ../results/ui_layout.json
usage: ui_layout_probe.py <configs.json>"""
import json, sys
from uilayout_lib import *
FONT = json.load(open(os.path.join(HERE, "..", "data", "font_death_text.json")))
LANG = json.load(open(os.path.join(HERE, "..", "data", "lang.json")))
G, FH = FONT["glyphs"], FONT["font"]

def measure(text):
    """ReLogic.Graphics.DynamicSpriteFont.MeasureString(text).X, one line, float32 steps (per UTF-16 unit)"""
    x = pend = 0.0; first = True
    b = text.encode("utf-16-le", "surrogatepass")
    for k in range(0, len(b), 2):
        g = G.get(chr(int.from_bytes(b[k:k + 2], "little"))) or G[FH["defaultCharacter"]]
        left = f32(g["left"])
        if first: left = max(left, 0.0)
        else: x = f32(x + f32(f32(FH["spacing"]) + pend))
        x = f32(x + f32(left + f32(g["width"])))
        pend = f32(g["right"]); first = False
    return f32(x + max(pend, 0.0))

ROWS = {0: "1234567890qwertyuiopasdfghjkl'zxcvbnm,.?", 2: "1234567890QWERTYUIOPASDFGHJKL'ZXCVBNM,.?",
        1: '1234567890!@#$%^&*()-_+=/\\{}[]<>;:"`|~£¥'}

def text_panel(text, scale, pl, pr, pt, pb, **style):
    """UITextPanel.SetText: textSize = (MeasureString(text).X, 32) * scale; Min = textSize + padding"""
    tx = f32(measure(text) * f32(scale)); ty = f32(f32(32.0) * f32(scale))
    st = dict(style, PaddingLeft=pl, PaddingRight=pr, PaddingTop=pt, PaddingBottom=pb,
              MinWidth=(f32(f32(tx + pl) + pr), 0.0), MinHeight=(f32(f32(ty + pt) + pb), 0.0))
    return st

def key_button(text, x, y, w, pl=0.0, pr=0.0, pt=12.0, pb=12.0):
    width = f32(f32(48.0 * w) + f32(4.0 * (w - 1)))
    return text_panel(text, 0.4, pl, pr, pt, pb, Width=(width, 0.0), Height=(37.0, 0.0),
                      Left=(f32(f32(52.0 * x) - f32(516.0 * 0.5)), 0.5), Top=(f32(41.0 * y), 0.0))

def tree(cfg):
    """[(name, parent path, style)] in Append order; paths index the parent's Elements list"""
    desktop = not cfg["gamepadHints"]; down = 50.0 if desktop else 0.0
    T = []
    tb = text_panel(cfg["text"], 0.78, 12.0, 12.0, 12.0, 12.0, Width=(516.0, 0.0), Height=(37.0, 0.0),
                    Top=(f32(down + f32(-50.0 + 270.0 - 10.0)), 0.0), HAlign=cfg["textBoxHAlign"])
    T.append(("textBox", [0], tb))
    lab = text_panel(LANG["ui"]["UI.EnterNewName"], 0.75, 0.0, 0.0, 0.0, 0.0, Width=(516.0, 0.0), Height=(37.0, 0.0),
                     Top=(f32(down + f32(-50.0 - 37.0 - 4.0 + 270.0)), 0.0), HAlign=0.5)
    T.append(("label", [0], lab))
    layer = dict(Width=(540.0, 0.0), Top=(270.0, 0.0), Height=(266.0, 0.0), HAlign=0.5)
    if desktop:
        T.append(("desktopLayer", [0], layer))
        s1 = 0.85 if cfg["saveHovered"] else 0.72; s2 = 0.85 if cfg["cancelHovered"] else 0.72
        T.append(("saveText", [0, 2], text_panel(LANG["ui"]["UI.Save"], s1, 0.0, 0.0, 12.0, 12.0, Height=(60.0, 0.0),
                                                 Width=(0.0, 0.4), HAlign=0.5, Top=(50.0, 0.0))))
        T.append(("cancelText", [0, 2], text_panel(LANG["ui"]["UI.Cancel"], s2, 12.0, 12.0, 12.0, 12.0, Height=(60.0, 0.0),
                                                   Width=(0.0, 0.4), HAlign=0.5, Top=(114.0, 0.0))))
    else:
        T.append(("gamepadLayer", [0], layer))
        T.append(("keyPanel", [0, 2], dict(Width=(0.0, 1.0), Height=(225.0, 0.0), PaddingLeft=12.0, PaddingRight=12.0,
                                           PaddingTop=12.0, PaddingBottom=12.0)))
        k = 0
        for x in range(10):
            for y in range(4):
                T.append(("key%d" % (y * 10 + x), [0, 2, 0], key_button(ROWS[cfg["keyState"]][y * 10 + x], x, y, 1))); k += 1
        T.append(("shift", [0, 2, 0], key_button("", 0, 4, 1, 0.0, 0.0, 0.0, 0.0)))
        T.append(("shiftIcon", [0, 2, 0, 40], dict(Width=(26.0, 0.0), Height=(26.0, 0.0), HAlign=0.5, VAlign=0.5)))
        T.append(("symbols", [0, 2, 0], key_button("@%", 1, 4, 1)))
        T.append(("space", [0, 2, 0], key_button(LANG_SPACE, 2, 4, 6)))
        T.append(("backspace", [0, 2, 0], key_button("", 8, 4, 2, 0.0, 0.0, 0.0, 0.0)))
        T.append(("backspaceIcon", [0, 2, 0, 43], dict(Width=(54.0, 0.0), Height=(26.0, 0.0), HAlign=0.5, VAlign=0.5)))
        T.append(("save", [0, 2], text_panel(LANG["ui"]["UI.Save"], 0.4, 0.0, 0.0, 12.0, 12.0, Height=(37.0, 0.0),
                                             Width=(0.0, 0.4), HAlign=1.0, VAlign=1.0)))
        T.append(("cancel", [0, 2], text_panel(LANG["ui"]["UI.Cancel"], 0.4, 12.0, 12.0, 12.0, 12.0, Height=(37.0, 0.0),
                                               Width=(0.0, 0.4), VAlign=1.0)))
    return T

LANG_SPACE = json.load(open(os.path.join(HERE, "..", "data", "vk_labels.json")))["ui"]["UI.SpaceButton"]

def paths(T):
    """element name -> index path from the stand-in root"""
    out = {"panel": [0]}; counts = {}
    for name, parent, _ in T:
        key = tuple(parent); i = counts.get(key, 0); counts[key] = i + 1
        out[name] = parent + [i]
    return out

def build(s, cfg):
    sw, sh, sc = cfg["screenWidth"], cfg["screenHeight"], cfg["uiScale"]
    new_root(s, f32(f32(sw) / f32(sc)), f32(f32(sh) / f32(sc)))
    add_state(s, [], 9999.0 if cfg["parked"] else 0.0)
    T = tree(cfg)
    for name, parent, style in T: add(s, parent, style)
    return T

def main():
    cfgs = json.load(open(sys.argv[1]))
    s = base()
    plans = []
    for n, cfg in enumerate(cfgs):
        for hal in (0.5, 1.0):                         # DrawSelf: HAlign 1 when the box is wider than its parent
            c = dict(cfg, textBoxHAlign=hal)
            T = build(s, c); P = paths(T)
            root_reg(s); s.callm2("_rc", "reg", "Recalculate", [])
            for name in ["panel"] + [t[0] for t in T]: read_dims(s, "c%d.h%d.%s" % (n, int(hal * 10), name), P[name])
            plans.append((n, hal, [t[0] for t in T]))
    res, log = run("ui_layout", s); r = dict(res)
    out = []
    for n, cfg in enumerate(cfgs):
        d5 = {name: get_dims(r, "c%d.h5.%s" % (n, name)) for name in ["panel"] + [p for (m, h, names) in plans if m == n and h == 0.5 for p in names]}
        wider = d5["textBox"]["_dimensions"][2] > d5["panel"]["_innerDimensions"][2]
        hal = 1.0 if wider else 0.5
        names = ["panel"] + [p for (m, h, ns) in plans if m == n and h == hal for p in ns]
        dims = {name: get_dims(r, "c%d.h%d.%s" % (n, int(hal * 10), name)) for name in names}
        out.append(dict(config=cfg, textBoxHAlign=hal, textWidth=measure(cfg["text"]), elements=dims))
    json.dump(out, open(os.path.join(HERE, "..", "results", "ui_layout.json"), "w"), indent=0, ensure_ascii=False)
    print("configs", len(out), "elements", sum(len(o["elements"]) for o in out),
          "right-aligned text boxes", sum(o["textBoxHAlign"] == 1.0 for o in out))

if __name__ == "__main__":
    main()
