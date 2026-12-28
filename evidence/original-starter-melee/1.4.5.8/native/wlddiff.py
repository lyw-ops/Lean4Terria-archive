"""Independent byte-level comparison of two vanilla .wld files (version 326).  usage: wlddiff.py <a.wld> <b.wld> [json-out]"""
import sys, os, json, struct
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "tools"))
import wld_probe as W
NAMES = ["fileHeader+formatHeader", "worldHeader+flags", "tiles", "chests", "signs", "npcs", "tileEntities", "weightedPressurePlates", "townManager", "bestiary", "creativePowers"]

def parse(path):
    d = open(path, "rb").read()
    r = W.R(d)
    fh = W.parse_file_header(r)
    offs = fh["section_offsets_raw"]
    r.p = offs[0]
    wh, _ = W.parse_world_header(r)
    r.p = offs[1]
    tiles, runs = W.parse_tiles(r, wh["maxTilesX"], wh["maxTilesY"], fh["frame_important"])
    tiles_end = r.p
    # footer = bool + string + int32 at the very end
    fr = W.R(d); fr.p = offs[-1]
    secs = {}
    bounds = [0] + offs
    for i, name in enumerate(NAMES):
        a = bounds[i]; b = bounds[i + 1] if i + 1 < len(bounds) else None
        secs[name] = (a, b)
    return dict(d=d, fh=fh, wh=wh, tiles=tiles, runs=runs, tiles_end=tiles_end, offs=offs, secs=secs)

def footer(d, start):
    p = start
    ok = d[p]; p += 1
    n = 0; shift = 0
    while True:
        b = d[p]; p += 1; n |= (b & 0x7F) << shift; shift += 7
        if not b & 0x80: break
    name = d[p:p + n].decode("utf-8"); p += n
    wid = struct.unpack_from("<i", d, p)[0]; p += 4
    return dict(flag=ok, name=name, worldId=wid, start=start, end=p, file_len=len(d))

def compare(A, B):
    out = {}
    fa, fb = A["fh"], B["fh"]
    out["file_header_diff"] = {k: (fa[k], fb[k]) for k in fa if k not in ("frame_important",) and fa[k] != fb[k]}
    out["frame_important_equal"] = fa["frame_important"] == fb["frame_important"]
    wa, wb = A["wh"], B["wh"]
    out["world_header_diff"] = {k: (wa[k], wb[k]) for k in set(wa) | set(wb) if wa.get(k) != wb.get(k)}
    out["world_header_field_count"] = len(wa)
    # sections
    sec = {}
    for name in NAMES:
        a0, a1 = A["secs"][name]; b0, b1 = B["secs"][name]
        ba = A["d"][a0:a1] if a1 else A["d"][a0:]
        bb = B["d"][b0:b1] if b1 else B["d"][b0:]
        sec[name] = dict(a_range=[a0, a1], b_range=[b0, b1], a_len=len(ba), b_len=len(bb), bytes_equal=ba == bb)
    out["sections"] = sec
    out["tiles_end_equals_offset2"] = [A["tiles_end"] == A["offs"][2], B["tiles_end"] == B["offs"][2]]
    out["tile_runs"] = [A["runs"], B["runs"]]
    ta, tb = A["tiles"], B["tiles"]
    diffs = []
    H = A["wh"]["maxTilesY"]
    fields = [f for f in ("type", "wall", "frame_x", "frame_y", "liquid", "liquid_type", "brick", "flags", "color", "wall_color") if hasattr(ta, f)]
    import itertools
    for f in fields:
        xa, xb = getattr(ta, f), getattr(tb, f)
        if xa != xb:
            for i, (u, v) in enumerate(zip(xa, xb)):
                if u != v: diffs.append(dict(x=i // H, y=i % H, field=f, a=u, b=v))
    out["tile_cell_diffs"] = diffs
    out["footer"] = [footer(A["d"], A["offs"][-1]) if False else None]
    return out

if __name__ == "__main__":
    A, B = parse(sys.argv[1]), parse(sys.argv[2])
    c = compare(A, B)
    # footer: after the last section (creative powers) comes the footer; find it by parsing backwards is ambiguous, so use the file tail
    for X, key in ((A, "a"), (B, "b")):
        d = X["d"]
        # footer string is the world name; search from the end for b"\x01" + len + name + int32
        name = X["wh"]["worldName"] if "worldName" in X["wh"] else X["wh"].get("name")
        nb = name.encode("utf-8")
        start = len(d) - 4 - len(nb) - 1 - 1
        c["footer_" + key] = footer(d, start)
    c["sizes"] = [len(A["d"]), len(B["d"])]
    print(json.dumps({k: v for k, v in c.items() if k != "tile_cell_diffs"}, indent=1, default=str)[:6000])
    print("tile cell diffs:", len(c["tile_cell_diffs"]), c["tile_cell_diffs"][:12])
    if len(sys.argv) > 3: json.dump(c, open(sys.argv[3], "w"), indent=1, default=str)
