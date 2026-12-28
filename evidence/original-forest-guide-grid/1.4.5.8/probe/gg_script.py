#!/usr/bin/env python3
"""The frame script for gg_capture.py -> work/script.json. Positions follow the layout the capture measures
(state 20,312; list inner top 499; recipe cells 44 x 44 from x = 37; guide slot 44,443 (39 x 39); filter tabs 40 wide
from x = 45, y 316..356; search bar 107,358 395 x 24) and are checked against the captured rectangles by the replay."""
import json, sys

def frames(vp, H):
    F = []
    def f(mouse, left=False, release=True, wheel=0, kind="away", typed=(), held=()):
        F.append(["f", list(mouse), left, release, wheel, kind, [list(x) for x in typed], list(held)])
    def click(mouse, kind):   # press (fresh), then release
        f(mouse, True, True, 0, kind + "-press"); f(mouse, False, False, 0, kind + "-release")
    rows = (H - 412 - 130 - 7) // 44 + 1
    f((5, 5))
    # a tab clicked within 200 ms of opening: UserInterface ignores clicks while _clickDisabledTimeRemaining > 0
    click((45 + 40 * 3 + 20, 336), "filter-locked")
    f((5, 5), kind="after-locked")
    for m, k in (((60, 460), "hover-guide"), ((44, 443), "hover-guide-edge"), ((43, 442), "miss-guide"), ((82, 481), "hover-guide-edge"),
                 ((83, 482), "miss-guide"), ((200, 370), "hover-search"), ((480, 370), "hover-search-cancel"),
                 ((70, 330), "hover-filter"), ((150, 340), "hover-filter"), ((470, 330), "hover-filter"), ((40, 293), "hover-toggle"),
                 ((250, 560), "hover-empty-grid"), ((30, 600), "hover-panel")):
        f(m, kind=k)
    # Wood on the mouse, put into the guide slot by a real click (ItemSlot.Handle(ref Main.guideItem, 7))
    F.append(["mouseitem", 9, 30])
    click((60, 460), "guide")
    f((5, 5))
    # hover sweep over the visible cells (centres) and their edges
    for r in range(rows + 1):
        for c in range(10):
            f((37 + 44 * c + 22, 499 + 44 * r + 22), kind="hover-cell")
    for x, y in ((37, 499), (36, 520), (80, 499), (81, 520), (477, 520), (476, 520), (300, 498)):
        f((x, y), kind="hover-cell-edge")
    click((37 + 44 * 2 + 20, 499 + 44 * 1 + 20), "select")
    f((5, 5), kind="selected")
    for x in range(140, 420, 24): f((x, 425), kind="hover-material")
    f((60, 405), kind="hover-create")
    click((37 + 44 * 7 + 20, 499 + 20), "select")
    f((5, 5), kind="selected")
    # wheel over the list, down to the end and back
    for w in (-120, -120, -120, -120, -120, -120, -120, -120, -120, -120, 120, 120, 120):
        f((250, 560), wheel=w, kind="wheel")
        f((250, 560), kind="after-wheel")
    f((37 + 44 * 3 + 22, 499 + 22), kind="hover-cell-scrolled")
    click((37 + 44 * 4 + 22, 499 + 44 + 22), "select-scrolled")
    f((5, 5), kind="selected")
    # a filter tab: press, release (toggles), the filtered grid, the same tab again
    for tab in (4, 8):
        click((45 + 40 * tab + 20, 336), "filter")
        f((5, 5), kind="filtered")
        f((37 + 22, 499 + 22), kind="hover-cell-filtered")
        click((45 + 40 * tab + 20, 336), "filter")
        f((5, 5), kind="unfiltered")
    # --- the rest of the desktop mouse / keyboard interactions ---
    def t(ch): return [ord(ch), ch]
    for _ in range(6): f((250, 560), wheel=120, kind="wheel-top")
    # scrollbar: grab the handle (top of the track), drag down and back, release; then press the track below the handle
    f((492, 525), kind="hover-handle")
    f((492, 525), True, True, kind="drag-press")
    for y in (535, 560, 600, 640, 700, 600, 525, 480):
        f((492, y), True, False, kind="drag-move")
    f((492, 480), False, False, kind="drag-release")
    f((492, 480), kind="after-drag")
    f((492, 640), True, True, kind="track-press")
    f((492, 640), False, False, kind="track-release")
    f((492, 640), kind="after-track")
    for _ in range(8): f((250, 560), wheel=120, kind="wheel-top")
    # clicking the already selected recipe again (grid cell, then the create slot)
    click((37 + 44 * 2 + 20, 499 + 44 + 20), "select")
    click((37 + 44 * 2 + 20, 499 + 44 + 20), "reselect")
    f((5, 5), kind="selected")
    click((60, 405), "reselect-create")
    f((5, 5), kind="selected")
    # search: click the box, type, backspace (held: one deletion, then the repeat), Enter
    click((300, 370), "search")
    for k in range(3): f((5, 5), kind="writing")
    f((5, 5), typed=[t("w"), t("O")], kind="type")
    f((5, 5), kind="writing")
    f((5, 5), typed=[t("o"), t("d")], kind="type")
    for k in range(25): f((5, 5), held=[8], kind="backspace")
    f((5, 5), kind="writing")
    f((5, 5), typed=[t("d")], kind="type")
    for k in range(45): f((5, 5), kind="writing")
    f((5, 5), typed=[[13, "\r"]], kind="enter")
    f((5, 5), kind="searched")
    f((37 + 22, 499 + 22), kind="hover-cell-searched")
    click((480, 370), "cancel")
    f((5, 5), kind="cancelled")
    # search with no match, Escape; a word with a space; clicking away ends the input
    click((300, 370), "search")
    f((5, 5), typed=[t("z"), t("q"), t("x")], kind="type")
    f((5, 5), kind="writing")
    f((5, 5), typed=[[27, "\x1b"]], kind="escape")
    f((5, 5), kind="searched")
    click((480, 370), "cancel")
    click((112, 370), "search-button")
    f((5, 5), typed=[t("w"), t("o"), t("o"), t("d"), t(" "), t("s")], kind="type")
    f((5, 5), kind="writing")
    click((250, 560), "click-away")
    f((5, 5), kind="searched")
    click((480, 370), "cancel")
    f((5, 5), kind="cancelled")
    # a text wider than the box: the box keeps what fits (TrimDisplayIfOverElementDimensions) and at most 50
    # characters, the search uses all of it; cancel while writing (the writing goes on, the next frame resets)
    click((300, 370), "search")
    f((5, 5), typed=[t(c) for c in "woodenwoodenwoodenwood"], kind="type-long")
    f((5, 5), typed=[t(c) for c in "WWWWWWWWWWWWWWWWWWWWWWWWWWWWWW"], kind="type-long")
    f((5, 5), kind="writing")
    click((480, 370), "cancel-writing")
    f((5, 5), kind="writing")
    # narrow characters: 60 fit the box, UITextBox keeps 50
    f((5, 5), typed=[t(".")] * 60, kind="type-long")
    f((5, 5), kind="writing")
    click((480, 370), "cancel-writing")
    f((5, 5), kind="writing")
    # Back pressed and released twice: back to the empty box, the hint again
    f((5, 5), typed=[t("a"), t("b")], kind="type")
    for k in range(2):
        f((5, 5), held=[8], kind="backspace")
        f((5, 5), kind="writing")
    # the search together with a filter tab (the press on the tab ends the writing)
    f((5, 5), typed=[t("w"), t("o")], kind="type")
    click((45 + 40 * 4 + 20, 336), "filter-search")
    f((5, 5), kind="filtered-searched")
    click((45 + 40 * 4 + 20, 336), "filter-search")
    click((480, 370), "cancel")
    f((5, 5), kind="cancelled")
    # the grid toggle: closes the grid (the classic view shows); its toggle there reopens the same window
    f((42, 285), kind="hover-toggle")
    f((42, 285), True, True, kind="toggle-press")
    f((42, 285), False, False, kind="closed")
    f((5, 5), kind="closed")
    F.append(["reopen"])
    for k in range(3): f((5, 5), kind="reopened")
    f((37 + 22, 499 + 22), kind="hover-cell")
    # other guide items (recipes with station requirements, a coloured item)
    for item, n in ((22, 5), (23, 12), (0, 0)):
        F.append(["guide", item, n])
        f((5, 5), kind="guide-item")
        click((37 + 22, 499 + 22), "select")
        f((5, 5), kind="selected")
        f((37 + 44 + 22, 499 + 22), kind="hover-cell")
    return F

script = [["v1", frames("v1", 704)], ["v2", frames("v2", 1080)], ["v3", frames("v3", int(1080 / 1.25))]]
json.dump(script, open(sys.argv[1], "w"))
print(sum(1 for vp, fr in script for x in fr if x[0] == "f"), "frames")
