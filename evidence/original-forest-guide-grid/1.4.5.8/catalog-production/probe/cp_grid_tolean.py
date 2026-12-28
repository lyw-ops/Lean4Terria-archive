#!/usr/bin/env python3
"""catalog-production copy of the grid round's gg_tolean.py: identical, except that an item texture with no XNB of its
own (ItemID.Sets.TextureCopyLoad, e.g. Images/Item_3665) gets no "tex" record (replay/Specials.lean reads none).

gg_capture.py + gg_data.py JSON -> the line cases the Lean replay reads.

usage: gg_tolean.py work/gg.json work/ggd.json ../cases

Writes ../cases/grid.txt and the two font row files ../cases/fonts/{mouse_text,item_stack}.txt (the same F / P / R / G
rows OriginalForestChatLayout.Font.parse reads, generated here from the read-only XNB, every glyph).

grid.txt (strings hex UTF-8, "-" for none / empty):
  tex NAME W H                          texture sizes (work/tex_sizes.json, from the XNB headers)
  lang KEY HEX                          title / guideEmpty / guideShowing / searchHint (as the vanilla frames drew them)
  item T W H COLOR ALPHA NAME SPECIAL ANIM VA_WHITE VA_DISABLED VC_WHITE VC_DISABLED   (COLOR, VA_*, VC_*: packed;
                                        VA / VC: vanilla Item.GetAlpha / GetColor of White and DisabledSlotColor; ANIM: FrameCount:Frame:PingPong of a
                                        DrawAnimationVertical, "-" for none)
  recipe I CREATE STACK REQTEXT FITS(11 x 0/1) MATERIALS(t:n,...) SEARCHLINES(hex,...: the create item's tooltip lines)
  open TAG W H UBITS FOCUS AVAIL_AT_FOCUS GUIDEOBJ LEFT
  reopen TAG W H UBITS FOCUS AVAIL_AT_FOCUS GUIDEOBJ LEFT  (the grid toggle reopening the kept window)
  frame TAG KIND W H UBITS MX MY LEFT RELEASE WHEEL G_TYPE G_STACK G_OBJ GA_TYPE GA_STACK HOLD AVAILABLE TYPED HELD
                                        (TYPED: code:hex,... text events; HELD: Keys,... held)
  out SEL FOCUS MOUSEINTERFACE HOVERITEM CLIPX CLIPY CLIPW CLIPH VIEWBITS RECIPES FILTERED PERLINE TITLE
      WRITING SEARCH DRAGGING VISIBLE PREVENT CRAFTINGHIDE
  s TEX F0 .. F12 COLOR EFFECTS          the vanilla sprites, in order
  end
"""
import sys, os, json, struct, re
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "probe", "tools"))
import xnb

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "probe")
h = lambda s: "-" if s is None or s == "" else s.encode("utf-8").hex()
b = lambda v: "1" if v else "0"
f2bits = lambda x: struct.unpack("<I", struct.pack("<f", x))[0]

def packed(s):
    m = re.match(r"\{R:(\d+) G:(\d+) B:(\d+) A:(\d+)\}", s)
    r, g, bl, a = map(int, m.groups())
    return r | (g << 8) | (bl << 16) | (a << 24)

def font_rows(path):
    f = xnb.read_font(os.path.join(xnb.CONTENT, path))
    pages = " ".join("%d,%d" % (p["texture"]["width"], p["texture"]["height"]) for p in f["pages"])
    codes = sorted(set(ord(c) for p in f["pages"] for c in p["chars"]))
    ranges = []
    for c in codes:
        if ranges and ranges[-1][1] == c - 1: ranges[-1][1] = c
        else: ranges.append([c, c])
    rows = ["F %d %d %d" % (f["spacing_bits"], f["line_spacing"], ord(f["default"])), "P " + pages,
            "R " + " ".join("%d-%d" % tuple(r) for r in ranges)]
    for i, p in enumerate(f["pages"]):
        for c, g, pd, k in zip(p["chars"], p["glyphs"], p["padding"], p["kerning"]):
            rows.append("G %d %d %s %s %s" % (ord(c), i, " ".join(map(str, g)), " ".join(map(str, pd)), " ".join(map(str, k))))
    return "\n".join(rows) + "\n"

UI_TEX = ["Images/UI/PanelBackground", "Images/UI/PanelBorder", "Images/UI/Bestiary/Button_Search_2",
          "Images/UI/Bestiary/Button_Search_Border", "Images/UI/SearchCancel", "Images/UI/CharCreation/Separator1",
          "Images/UI/Scrollbar2", "Images/UI/ScrollbarInner", "Images/UI/Creative/Infinite_Tabs_B_2",
          "Images/UI/Creative/Infinite_Icons", "Images/Inventory_Back", "Images/Inventory_Back4",
          "Images/Inventory_Back18", "Images/Inventory_Back24", "Images/Extra_54", "Images/UI/Craft",
          "Images/Black_Tile", "Images/UI/Craft_Toggle_4", "Images/UI/Craft_Toggle_5"]

def main():
    cap, dat, out = json.load(open(sys.argv[1])), json.load(open(sys.argv[2])), sys.argv[3]
    f, r, it = cap["flat"], dat["r"], dat["i"]
    sizes = json.load(open(os.path.join(HERE, "work", "tex_sizes.json")))
    os.makedirs(os.path.join(out, "fonts"), exist_ok=True)
    open(os.path.join(out, "fonts", "mouse_text.txt"), "w").write(font_rows("Fonts/Mouse_Text.xnb"))
    open(os.path.join(out, "fonts", "item_stack.txt"), "w").write(font_rows("Fonts/Item_Stack.xnb"))
    L = []
    for t in UI_TEX + ["Images/Item_%d" % x for x in dat["items"]]:
        if t not in sizes: continue
        w, hh = sizes[t]; L.append("tex %s %d %d" % (t, w, hh))
    # the strings the vanilla frames drew: the title (UIText), Lang.inter[24] / [21] are in work/lang (gg_lang.json)
    lang = json.load(open(os.path.join(HERE, "work", "gg_lang.json")))
    for k in ("title", "guideEmpty", "guideShowing", "searchHint"):
        L.append("lang %s %s" % (k, h(lang[k])))
    bossbag = set(x for x in it["bossbag"] if not isinstance(x, list))
    for t in dat["items"]:
        p = "i%d." % t
        special, anim = None, "-"
        if not it[p + "noAnimation"]:
            if it[p + "anim.kind"] == "Terraria.DataStructures.DrawAnimationVertical":
                anim = "%d:%d:%d" % (it[p + "anim.FrameCount"], it[p + "anim.Frame"], int(it[p + "anim.PingPong"]))
            else: special = "Main.itemAnimations: " + it[p + "anim.kind"]
        elif it[p + "glowMask"] != -1: special = "glowMask %d" % it[p + "glowMask"]
        elif t in bossbag: special = "ItemID.Sets.BossBag"
        w, hh = sizes.get("Images/Item_%d" % t, (0, 0))
        L.append("item %d %d %d %d %d %s %s %s %d %d %d %d" % (t, w, hh, packed(it[p + "color"]), it[p + "alpha"], h(it[p + "name"]),
                 h(special), anim, packed(it[p + "alpha.white"]), packed(it[p + "alpha.disabled"]), packed(it[p + "getcolor.white"]),
                 packed(it[p + "getcolor.disabled"])))
    for x in dat["recipes"]:
        p = "r%d." % x
        mats = []
        for k in range(15):
            if r[p + "req%d.type" % k] <= 0: break
            mats.append("%d:%d" % (r[p + "req%d.type" % k], r[p + "req%d.stack" % k]))
        lines = [r[p + "line%d" % k] for k in range(30) if r.get(p + "line%d" % k)]
        L.append("recipe %d %d %d %s %s %s %s" % (x, r[p + "create.type"], r[p + "create.stack"], h(r[p + "reqtext"]),
                 "".join(b(r[p + "fit%d" % k]) for k in range(11)), ",".join(mats) or "-", ",".join(map(h, lines)) or "-"))
    vps = cap["viewports"]
    ev = sorted(cap["events"], key=lambda e: e["before"])
    guide, gobj, hold = (0, 0), None, False
    ei = 0
    for n, fr in enumerate(cap["frames"]):
        while ei < len(ev) and ev[ei]["before"] <= n:
            e = ev[ei]; ei += 1
            if e["kind"] in ("open", "reopen"):
                W, H, u = vps[e["vp"]]
                t = e["tag"]; gobj = f[t + ".guideObject"]
                if e["kind"] == "open": guide = (0, 0)
                av = [x for x in f[t + ".available"] if not isinstance(x, list)]
                foc = f[t + ".focusRecipe"]
                L.append("%s %s %d %d %d %d %d %d %s" % (e["kind"], t, W, H, f2bits(u), foc, av[foc] if foc < len(av) else 0, gobj, b(f[t + ".mouseLeft"])))
            elif e["kind"] == "guide":
                guide = (e["type"], e["stack"] if e["type"] else 0); gobj = f[e["tag"] + ".guideObject"]
            elif e["kind"] == "mouseitem":
                hold = e["type"] > 0
        t = fr["tag"]; o = lambda k: f[t + ".out." + k]
        W, H, u = vps[fr["vp"]]
        num = o("numAvailable")
        av = [x for x in o("available") if not isinstance(x, list)][:num]
        typed = ",".join("%d:%s" % (c, h(x)) for c, x in fr.get("typed", [])) or "-"
        held = ",".join(map(str, fr.get("held", []))) or "-"
        L.append("frame %s %s %d %d %d %d %d %s %s %d %d %d %d %d %d %s %s %s %s" % (
            t, fr["kind"], W, H, f2bits(u), fr["mouse"][0], fr["mouse"][1], b(fr["left"]), b(fr["release"]), fr["wheel"],
            guide[0], guide[1], gobj, o("guideItem.type"), o("guideItem.stack"), b(hold), ",".join(map(str, av)) or "-",
            typed, held))
        L.append("out %s %d %s %d %d %d %d %d %d %d %d %d %s %s %s %s %s %s %s" % (
            "-" if o("sel.null") else o("sel.value"), o("focusRecipe"), b(o("mouseInterface")), o("hoverItem"),
            o("clip.X"), o("clip.Y"), o("clip.Width"), o("clip.Height"), o("view") if isinstance(o("view"), int) else f2bits(o("view")),
            o("_recipes.n"), o("_filteredRecipes.n"), o("perLine"), h(o("title")),
            b(o("writing")), h(o("search")), b(o("dragging")), b(o("visible")), b(o("prevent")), b(o("craftingHide"))))
        for sp in f[t + ".sprites"]:
            L.append("s %s %s %d %d" % (sp["tex"], " ".join(map(str, sp["f"])), sp["color"], sp["effects"]))
        L.append("end")
        guide = (o("guideItem.type"), o("guideItem.stack") if o("guideItem.type") else 0); gobj = o("guideObject")
        hold = o("mouseItem.type") > 0
    open(os.path.join(out, "grid.txt"), "w").write("\n".join(L) + "\n")
    print(len(cap["frames"]), "frames,", sum(1 for l in L if l.startswith("s ")), "sprites ->", os.path.join(out, "grid.txt"))

main()
