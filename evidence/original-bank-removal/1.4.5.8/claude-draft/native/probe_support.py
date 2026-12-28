#!/usr/bin/env python3
"""Support re-check matrix, vanilla 1.4.5.8 direct calls on the seed42 copy (screenPosition (0,0), dedServ host).
For each object (Piggy Bank 29, Work Bench 18, Safe 97, Void Vault 491, Defender's Forge 463) and each variant of the
tile under its left bottom cell, the region x 2056..2066 / y 286..297 is rewritten with raw tiles (op 2: air above,
dirt row 296-297, the object with native frames, bottom row y 295, left column x 2060), Main.rand = new UnifiedRandom(1),
then one vanilla call: WorldGen.TileFrame(cell) on a chosen object cell, or WorldGen.KillTile(cell) on a support cell.
Recorded: region before/after (type, active, halfBrick, inActive, slope, frames), world items 0-3 (position / velocity
bits) and the sample count.  -> work/support_matrix.json"""
import json
from banklib import *
from voidlib import WF
from rng_analyze import seed_state
from placelib import draws_between
from craftlib import CStream

X0, Y0, X1, Y1 = 2056, 286, 2066, 297
OBJ = {29: (2, 1), 18: (2, 1), 97: (2, 2), 491: (3, 3), 463: (3, 4)}
DIRT = dict(type=0)
SUPPORT = {
    "dirt": dict(type=0), "empty": None, "half": dict(type=0, halfBrick=True), "slope1": dict(type=0, slope=1),
    "slope3": dict(type=0, slope=3), "actuated": dict(type=0, inActive=True), "platform": dict(type=19, frameX=0, frameY=0),
    "platform_slope1_frame0": dict(type=19, slope=1, frameX=0, frameY=0), "platform_slope1_frame8": dict(type=19, slope=1, frameX=144, frameY=0),
    "table": dict(type=18, frameX=0, frameY=0), "table_actuated": dict(type=18, frameX=0, frameY=0, inActive=True),
    "table_half": dict(type=18, frameX=0, frameY=0, halfBrick=True), "table_slope1": dict(type=18, frameX=0, frameY=0, slope=1)}
CASES = []
for typ in OBJ:
    for v in SUPPORT: CASES.append(dict(name="%d_%s" % (typ, v), obj=typ, support=v, call="frame", at="topleft"))
# trigger position: same broken object, framed from other cells
for typ in OBJ:
    for at in ("bottomright", "middle"):
        CASES.append(dict(name="%d_empty_frame_%s" % (typ, at), obj=typ, support="empty", call="frame", at=at))
# the realistic path: KillTile of a support cell (dirt under the object), from each bottom column
for typ in (97, 491, 463, 18):
    w, h = OBJ[typ]
    for dx in range(w):
        CASES.append(dict(name="%d_kill_support_col%d" % (typ, dx), obj=typ, support="dirt", call="kill", col=dx))
# piggy bank standing on a work bench: killing either bench cell (bench itself framed by KillTile's SquareTileFrame)
CASES.append(dict(name="29_on_bench_kill_bench_left", obj=29, support="table", call="kill_bench", col=0))
CASES.append(dict(name="29_on_bench_kill_bench_right", obj=29, support="table", call="kill_bench", col=1))
# safe on a work bench, killing the bench's left cell
CASES.append(dict(name="97_on_bench_kill_bench_left", obj=97, support="bench_row", call="kill_bench", col=0))


def write_case(s, c):
    c["_objcells"] = set()
    for x in range(X0, X1 + 1):
        for y in range(Y0, Y1 + 1):
            if y < 296: s.tile(dict(x=x, y=y, type=0, active=False))
            else: s.tile(dict(x=x, y=y, type=0))
    typ = c["obj"]; w, h = OBJ[typ]
    left, bottom = 2060, 295
    if typ == 29 or c["support"] == "bench_row":
        # Piggy Bank needs tables under both cells; a 2-wide work bench in row 296 (frames 0,0 / 18,0); the safe on a bench too
        s.tile(dict(x=left, y=296, type=18, frameX=0, frameY=0)); s.tile(dict(x=left + 1, y=296, type=18, frameX=18, frameY=0))
        c["_objcells"] |= {(left, 296), (left + 1, 296)}
    sup = SUPPORT.get(c["support"], DIRT) if c["support"] != "bench_row" else None
    if c["support"] not in ("bench_row",) and not (typ == 29 and c["support"] == "table"):
        if sup is None: s.tile(dict(x=left, y=296, type=0, active=False))
        else:
            s.tile(dict(dict(x=left, y=296), **sup))
            if sup.get("type") == 18: c["_objcells"].add((left, 296))
    for dx in range(w):
        for dy in range(h):
            s.tile(dict(x=left + dx, y=bottom - h + 1 + dy, type=typ, frameX=18 * dx, frameY=18 * dy))
            c["_objcells"].add((left + dx, bottom - h + 1 + dy))


def call(s, c):
    typ = c["obj"]; w, h = OBJ[typ]; left, top = 2060, 295 - h + 1
    if c["call"] == "frame":
        x, y = {"topleft": (left, top), "bottomright": (left + w - 1, 295), "middle": (left + w // 2, top + h // 2)}[c["at"]]
        c["cell"] = [x, y]
        s.callm2("_tf", "static", "TileFrame", [("i32", x), ("i32", y), ("bool", False), ("bool", False)], static_type="Terraria.WorldGen")
    else:
        x, y = left + c["col"], 296
        c["cell"] = [x, y]
        s.callm2("_kt", "static", "KillTile", [("i32", x), ("i32", y), ("bool", False), ("bool", False), ("bool", False)], static_type="Terraria.WorldGen")


def main():
    s = CStream(); setup_native(s, [(2, 3509, 1)], 2057, 296, WORLD)
    s.setf("Main", "screenPosition", "vec2", (0.0, 0.0))
    for i, c in enumerate(CASES):
        s.clear_items(); write_case(s, c)
        s.seed(7)      # the settle pass re-rolls terrain frame variants: draw them from a fixed stream
        # settle terrain frames (dirt / platforms) so that the measured call only re-frames what it changes;
        # object and work bench cells are left alone (framing them would already run their checks)
        for x in range(X0, X1 + 1):
            for y in range(Y0, Y1 + 1):
                if (x, y) not in c["_objcells"]:
                    s.callm2("_st", "static", "TileFrame", [("i32", x), ("i32", y), ("bool", True), ("bool", False)], static_type="Terraria.WorldGen")
        s.dump2("c%d.before" % i, X0, Y0, X1, Y1)
        s.seed(1); call(s, c)
        s.rng_state("c%d.rng" % i)
        s.dump2("c%d.after" % i, X0, Y0, X1, Y1)
        s.items("c%d.items" % i)
        s.defsnap([("witem", n, k) for n, k in WF])
        for k in range(4): s.snapi("c%d.w%d" % (i, k), k)
    res, _ = run_named("probe_support", s); r = dict(res)
    def cells(raw):
        out = []
        for (x, y), v in sorted(cells2(raw, X0, Y0, X1, Y1).items()):
            if v["active"] or v["inActive"]:
                out.append([x, y, v["type"], v["frameX"], v["frameY"], v["slope"], int(v["half"]), int(v["inActive"])])
        return out
    out = []
    for i, c in enumerate(CASES):
        st = [r["c%d.rng.seed%d" % (i, k)] for k in range(56)]
        n, _ = draws_between(0, seed_state(1), st)
        items = []
        for d in r["c%d.items" % i]:
            wv = {k.replace("witem.", ""): v for k, v in r["c%d.w%d" % (i, d["slot"])].items()}
            items.append(dict(slot=d["slot"], type=d["type"], stack=d["stack"], pos=[int(b, 16) for b in wv["position_bits"]],
                              vel=[int(b, 16) for b in wv["velocity_bits"]]))
        c = {k: v for k, v in c.items() if not k.startswith("_")}
        out.append(dict(c, box=[X0, Y0, X1, Y1], before=cells(r["c%d.before" % i]), after=cells(r["c%d.after" % i]), draws=n, items=items))
    json.dump(dict(source="vanilla 1.4.5.8 direct WorldGen.TileFrame / KillTile, Main.rand = new UnifiedRandom(1) per case", cases=out),
              open("work/support_matrix.json", "w"))
    for o in out:
        destroyed = any(x[2] == o["obj"] for x in o["before"]) and not any(x[2] == o["obj"] for x in o["after"])
        print("%-34s %-9s draws %d items %s" % (o["name"], "DESTROYED" if destroyed else "stays", o["draws"], [(d["type"], d["pos"]) for d in o["items"]]))


if __name__ == "__main__":
    main()
