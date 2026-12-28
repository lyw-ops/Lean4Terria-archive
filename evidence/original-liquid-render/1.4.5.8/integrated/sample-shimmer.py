#!/usr/bin/env python3
"""Capture shader-independent shimmer values from the installed game assemblies."""
import json
import re
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "probe"))
from capture_render import CStream, LRT, lr_reg, regfield, run_named, setup_native

samples = []
s = CStream()
setup_native(s, [], 2040, 296)
s.b += bytes([85])
for time in (0, 5, 30, 157, 360, 206000, 215999):
    s.setf("Main", "timeForVisualEffects", "f64", time)
    for x, y in ((4, 12), (18, 36), (200, 450), (841, 387), (2089, 309), (2112, 311), (2125, 307), (4100, 1040), (8230, 2100)):
        for top in (False, True):
            tag = str(len(samples))
            coords = [("f32", x), ("f32", y)]
            s.callm2(tag + "base", "static", "GetShimmerBaseColor", coords, ret="reg", static_type=LRT)
            for channel in "XYZW":
                regfield(s, tag + channel, channel, "f32")
            s.callm2(tag + "glitter", "static", "GetShimmerGlitterColor",
                     [("bool", top)] + coords, ret="reg", static_type=LRT)
            s.callm2(tag + "rgba", "reg", "ToString", [], ret="str")
            lr_reg(s)
            s.callm2(tag + "frame", "reg", "GetShimmerFrame", [("bool", top)] + coords, ret="i32")
            samples.append((time, top, x, y))

result, log = run_named("lr_integrated_shimmer", s)
raw = dict(result)
out = []
for i, (time, top, x, y) in enumerate(samples):
    tag = str(i)
    base = [raw[tag + channel] for channel in "XYZW"]
    glitter = list(map(int, re.findall(r"[RGBA]:(\d+)", raw[tag + "rgba"]["ret"])))
    assert len(glitter) == 4, raw[tag + "rgba"]
    out.append(dict(time=time, top=top, x=x, y=y, base=base, glitter=glitter, frame=raw[tag + "frame"]["ret"]))
(here / "shimmer-native.json").write_text(json.dumps(out, indent=2) + "\n")
print(f"{len(out)} native base vectors, glitter colors and frame indices")
