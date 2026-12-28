#!/usr/bin/env python3
"""Vanilla 1.4.5.8 tables behind wall placement / framing / hammering, read from the initialised runtime (server
assembly, after Main.Initialize; Framing.Initialize is run explicitly as the client does at start-up):
  Framing.wallFrameLookup[mask][number] (Point16), Framing.centerWallFrameLookup[x%3][y%3], Framing.wallFrameSize,
  Framing.phlebasTileFrameNumberLookup[y%4][x%3], Framing.lazureTileFrameNumberLookup[x%2][y%2],
  Main.wallHouse, Main.wallLargeFrames, Main.wallDungeon, TileID.Sets.TruncatesWalls, TileID.Sets.FramesOnKillWall,
  WorldGen.KillWall_GetItemDrops for every wall type (wall written to a scratch cell), WallID.Count,
  and the item stats of Wood Wall 93 and Wooden Hammer 2746.  -> work/wall_tables.json"""
import json
from voidlib import *
from craftlib import CStream

s = CStream(); setup_native(s, [], 2057, 296, WORLD)
s.callstatic("Terraria.Framing", "Initialize")
sf2reg(s, "Terraria.Main", "wallHouse"); s.callm2("_l", "reg", "get_Length", [], ret="i32")
sf2reg(s, "Terraria.Framing", "wallFrameLookup"); s.callm2("_m", "reg", "get_Length", [], ret="i32")
res, _ = run_named("wall_tables_probe", s)   # first pass only to learn array lengths
r = dict(res); NW = r["_l"]["ret"]; NM = r["_m"]["ret"]; print("lengths", NW, NM)
# second pass with the right bounds
s = CStream(); setup_native(s, [], 2057, 296, WORLD); s.callstatic("Terraria.Framing", "Initialize")
def sf(field, cls="Terraria.Framing"): sf2reg(s, cls, field)
sf2reg(s, "Terraria.Framing", "wallFrameLookup"); s.callm2("Llen", "reg", "get_Length", [], ret="i32")
for m in range(NM):
    for n in range(3):
        for c in ("X", "Y"):
            sf("wallFrameLookup"); regidx(s, m); regidx(s, n); regf(s, c); s.callm2("L.%d.%d.%s" % (m, n, c), "reg", "ToString", [], ret="str")
for a in range(3):
    for b in range(3):
        sf("centerWallFrameLookup"); regidx(s, a); regidx(s, b); s.callm2("C.%d.%d" % (a, b), "reg", "ToString", [], ret="str")
for a in range(4):
    for b in range(3):
        sf("phlebasTileFrameNumberLookup"); regidx(s, a); regidx(s, b); s.callm2("P.%d.%d" % (a, b), "reg", "ToString", [], ret="str")
for a in range(2):
    for b in range(2):
        sf("lazureTileFrameNumberLookup"); regidx(s, a); regidx(s, b); s.callm2("Z.%d.%d" % (a, b), "reg", "ToString", [], ret="str")
for c in ("X", "Y"):
    sf("wallFrameSize"); regf(s, c); s.callm2("S." + c, "reg", "ToString", [], ret="str")
for w in range(NW):
    for fld, cls in (("wallHouse", "Terraria.Main"), ("wallLargeFrames", "Terraria.Main"), ("wallDungeon", "Terraria.Main")):
        sf2reg(s, cls, fld); regidx(s, w); s.callm2("%s.%d" % (fld, w), "reg", "ToString", [], ret="str")
NT = 754
for t in range(NT):
    for fld in ("TruncatesWalls", "FramesOnKillWall"):
        sf2reg(s, "Terraria.ID.TileID+Sets", fld); regidx(s, t); s.callm2("%s.%d" % (fld, t), "reg", "ToString", [], ret="str")
    sf2reg(s, "Terraria.Main", "tileHammer"); regidx(s, t); s.callm2("tileHammer.%d" % t, "reg", "ToString", [], ret="str")
# wall drops: write the wall to scratch cell (2000, 300) and ask KillWall_GetItemDrops(tile)
for w in range(1, NW):
    s.setwall(2000, 300, w)
    s.callm2("drop.%d" % w, "static", "KillWall_GetItemDrops", [("tile", (2000, 300))], ret="i32", static_type="Terraria.WorldGen")
for item in (93, 2746, 30, 26):
    s.setinv(0, item, 1)
    for f in ("createWall", "useTime", "useAnimation", "consumable", "hammer", "tileBoost", "autoReuse", "useStyle", "maxStack"):
        item_field(s, "inventory", 0, f, "item.%d.%s" % (item, f))
s.getf("wallSpeed", "player", "wallSpeed", "f32"); s.getf("blockRange", "player", "blockRange", "i32")
s.getf("tileRangeX", "player", "tileRangeX", "i32"); s.getf("tileRangeY", "player", "tileRangeY", "i32")
res, _ = run_named("wall_tables", s); r = dict(res)
v = lambda k: int(r[k]["ret"])
out = dict(
    wallFrameLookup_length=r["Llen"]["ret"],
    wallFrameLookup=[[[v("L.%d.%d.X" % (m, n)), v("L.%d.%d.Y" % (m, n))] for n in range(3)] for m in range(NM)],
    centerWallFrameLookup=[[v("C.%d.%d" % (a, b)) for b in range(3)] for a in range(3)],
    phlebasTileFrameNumberLookup=[[v("P.%d.%d" % (a, b)) for b in range(3)] for a in range(4)],
    lazureTileFrameNumberLookup=[[v("Z.%d.%d" % (a, b)) for b in range(2)] for a in range(2)],
    wallFrameSize=[v("S.X"), v("S.Y")], wallCount=NW,
    wallHouse=[w for w in range(NW) if r["wallHouse.%d" % w]["ret"] == "True"],
    wallLargeFrames={w: v("wallLargeFrames.%d" % w) for w in range(NW) if v("wallLargeFrames.%d" % w) != 0},
    wallDungeon=[w for w in range(NW) if r["wallDungeon.%d" % w]["ret"] == "True"],
    TruncatesWalls=[t for t in range(NT) if r["TruncatesWalls.%d" % t]["ret"] == "True"],
    FramesOnKillWall=[t for t in range(NT) if r["FramesOnKillWall.%d" % t]["ret"] == "True"],
    tileHammer=[t for t in range(NT) if r["tileHammer.%d" % t]["ret"] == "True"],
    wallDrops={w: r["drop.%d" % w]["ret"] for w in range(1, NW)},
    items={item: {f: r["item.%d.%s" % (item, f)]["ret"] for f in ("createWall", "useTime", "useAnimation", "consumable", "hammer", "tileBoost", "autoReuse", "useStyle", "maxStack")} for item in (93, 2746, 30, 26)},
    player=dict(wallSpeed=r["wallSpeed"], blockRange=r["blockRange"], tileRangeX=r["tileRangeX"], tileRangeY=r["tileRangeY"]))
json.dump(out, open("work/wall_tables.json", "w"), indent=0)
print("wallFrameLookup len", out["wallFrameLookup_length"], "size", out["wallFrameSize"], "walls", NW)
print("lookup", out["wallFrameLookup"]); print("center", out["centerWallFrameLookup"]); print("large", out["wallLargeFrames"])
print("house count", len(out["wallHouse"]), "4 in house", 4 in out["wallHouse"], "2 in house", 2 in out["wallHouse"])
print("drops 1..10", [out["wallDrops"][w] for w in range(1, 11)]); print("items", out["items"]); print("player", out["player"])
print("TruncatesWalls", out["TruncatesWalls"]); print("FramesOnKillWall", out["FramesOnKillWall"][:30])
