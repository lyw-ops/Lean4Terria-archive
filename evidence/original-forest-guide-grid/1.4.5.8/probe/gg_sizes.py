#!/usr/bin/env python3
"""Width / height of every Texture2D XNB under the installed Content/Images (read only) -> work/tex_sizes.json.
Only the first LZX frame is expanded (the Texture2D header is in its first bytes), with xnb_size.py's libarchive
cabinet wrapper. usage: gg_sizes.py"""
import os, sys, json, struct
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "tools"))
import xnb as XNB
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "tools", "xnb_size.py")).read().split("for name in sys.argv[1:]:")[0]
ns = {"__name__": "xnb_size_lib"}; exec(compile(src, "xnb_size.py", "exec"), ns)
expand = ns["expand"]
root = os.path.join(XNB.CONTENT, "Images")
out = {}
for r, ds, fs in os.walk(root):
    for f in sorted(fs):
        if not f.endswith(".xnb"): continue
        p = os.path.join(r, f)
        raw = open(p, "rb").read()
        if raw[5] & 0x80:
            data = raw[14:]
            explicit = data[0] == 255; h = 5 if explicit else 2
            plain = struct.unpack(">H", data[1:3])[0] if explicit else 32768
            packed = struct.unpack(">H", data[h - 2:h])[0]
            body = expand(data[:h + packed], min(plain, struct.unpack_from("<I", raw, 10)[0]))
        else:
            body = raw[10:]
        rd = XNB.R(body)
        readers = [(rd.string(), rd.i32()) for _ in range(rd.var())]
        rd.var()
        tid = rd.var()
        if tid == 0 or "Texture2DReader" not in readers[tid - 1][0]: continue
        fmt, w, hh = rd.i32(), rd.i32(), rd.i32()
        out[os.path.relpath(p, XNB.CONTENT)[:-4]] = [w, hh]
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "work", "tex_sizes.json"), "w"), sort_keys=True)
print(len(out), "textures")
