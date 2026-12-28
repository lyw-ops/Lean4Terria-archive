#!/usr/bin/env python3
"""Vanilla crafting-grid frames (NewCraftingUI, the grid round's capture code) with special-icon materials in the guide
slot, under non-start values of the globals the icons read.

usage: cp_specials.py capture   -> ../../probe/work/cpsp.json   (then cp_grid-style data pass: cp_specials.py data)
       cp_specials.py data      -> ../../probe/work/cpspd.json

Each block opens the window in a viewport, sets Main.DiscoR/G/B, Main.gFade, Main.essScale, LocalPlayer.miscCounter and
Main.GlobalTimeWrappedHourly to one of cp_icons.STATES (recorded in the capture as event "state"), puts a material in
the guide slot (the real ItemSlot.Handle click with the item on the mouse) and runs hover / select / wheel frames over
the grid, the selected recipe's create and material slots."""
import sys, os, json
CP_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, CP_HERE)
GRID_PROBE = os.path.normpath(os.path.join(CP_HERE, "..", "..", "probe"))
sys.path.insert(0, GRID_PROBE); os.chdir(GRID_PROBE)
import cp_order  # noqa: F401
import gg_capture as gc
from gg_capture import *  # noqa: E402

STATES = [
    dict(discoR=255, discoG=0, discoB=0, gFade=0, essScale=1.0, misc=0, gt=0.0),
    dict(discoR=37, discoG=200, discoB=90, gFade=133, essScale=0.83, misc=47, gt=12.5),
    dict(discoR=0, discoG=255, discoB=255, gFade=101, essScale=0.7, misc=299, gt=2999.9),
    dict(discoR=128, discoG=64, discoB=7, gFade=150, essScale=0.9512, misc=152, gt=1.0),
]
# (guide material, stack, viewport, state)
BLOCKS = [(520, 12, "v1", 1), (521, 7, "v1", 2), (575, 3, "v3", 3), (549, 20, "v1", 1), (548, 5, "v2", 2),
          (547, 9, "v1", 3), (3456, 18, "v1", 1), (3457, 4, "v3", 2), (3458, 30, "v1", 3), (3459, 2, "v1", 2),
          (1508, 15, "v1", 1), (501, 25, "v1", 3), (502, 10, "v2", 1), (522, 6, "v1", 2), (1332, 8, "v1", 3),
          (530, 50, "v1", 1), (3460, 11, "v1", 2), (1225, 4, "v1", 3)]

def set_state(s, st):
    for f, k in (("DiscoR", "discoR"), ("DiscoG", "discoG"), ("DiscoB", "discoB")): s.setf("Main", f, "i32", st[k])
    s.setf("Main", "gFade", "u8", st["gFade"])
    s.setf("Main", "essScale", "f32", st["essScale"])
    s.setf("Main", "GlobalTimeWrappedHourly", "f32", st["gt"])
    s.setf("player", "miscCounter", "i32", st["misc"])

def script():
    out = []
    for g, n, vp, k in BLOCKS:
        H = gc.VIEWPORTS[vp][1]
        F = [["state", k], ["mouseitem", g, n]]
        def f(mouse, left=False, release=True, wheel=0, kind="away"):
            F.append(["f", list(mouse), left, release, wheel, kind, [], []])
        def click(mouse, kind):
            f(mouse, True, True, 0, kind + "-press"); f(mouse, False, False, 0, kind + "-release")
        f((5, 5))
        for _ in range(12): f((5, 5), kind="wait-lockout")       # the 200 ms click lockout after opening
        click((60, 460), "guide")
        f((5, 5), kind="guided")
        for c in range(10): f((37 + 44 * c + 22, 499 + 22), kind="hover-cell")
        click((37 + 44 * 0 + 20, 499 + 20), "select")
        f((5, 5), kind="selected")
        for x in range(140, 420, 32): f((x, 425), kind="hover-material")
        f((60, 405), kind="hover-create")
        f((250, 560), wheel=-120, kind="wheel"); f((250, 560), kind="after-wheel")
        click((37 + 44 * 1 + 20, 499 + 20), "select")
        f((5, 5), kind="selected")
        out.append([vp, F])
    return out

def capture(name):
    plan = script()
    s, world = setup(name)
    frames, events = [], []
    for vp, steps in plan:
        set_guide(s, 0, 0)
        tag = "open%d" % len(events)
        open_grid(s, vp, tag)
        events.append(dict(kind="open", tag=tag, vp=vp, before=len(frames)))
        for st in steps:
            if st[0] == "state":
                set_state(s, STATES[st[1]]); events.append(dict(kind="state", state=st[1], before=len(frames))); continue
            if st[0] == "mouseitem":
                s.setmouse(st[1], st[2]); events.append(dict(kind="mouseitem", type=st[1], stack=st[2], before=len(frames))); continue
            tag = "f%d" % len(frames)
            _, mouse, left, release, wheel, kind = st[:6]
            frame(s, tag, vp, tuple(mouse), left, release, wheel, [], [])
            frames.append(dict(tag=tag, vp=vp, mouse=mouse, left=left, release=release, wheel=wheel, kind=kind, typed=[], held=[]))
        s.setmouse(0, 0)
        close_grid(s)
    set_state(s, STATES[0])
    res, log = run_named(name, s); os.remove(world)
    flat = dict((t, v["ret"] if isinstance(v, dict) and "ret" in v else v) for t, v in res)
    json.dump(dict(viewports=VIEWPORTS, frames=frames, events=events, flat=flat, states=STATES),
              open(os.path.join(WORK, name + ".json"), "w"))
    print(len(frames), "frames,", sum(len(flat[f["tag"] + ".sprites"]) for f in frames), "sprites")

if __name__ == "__main__":
    if sys.argv[1] == "capture": capture("cpsp")
    else:
        import runpy
        sys.argv = ["gg_data.py", "cpspd", "work/cpsp.json"]; runpy.run_path("gg_data.py", run_name="__main__")
