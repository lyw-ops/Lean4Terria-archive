import struct
from minelib import *

CELL = struct.Struct("<HBBBBhhHiiBBBB")
assert CELL.size == 24

class FStream(MStream):
    def dump2(self, tag, x0, y0, x1, y1):
        self.b += bytes([56]) + struct.pack("<4i", x0, y0, x1, y1)
        self.plan.append((tag, ("raw", (x1 - x0 + 1) * (y1 - y0 + 1) * CELL.size)))
    def seed(self, n):
        self.b += bytes([57]) + struct.pack("<i", n)
    def tileframe(self, x, y, reset=True, nobreak=True):
        self.callm("tf", "static", "TileFrame", [("i32", x), ("i32", y), ("bool", reset), ("bool", nobreak)], static_type="Terraria.WorldGen")
    def wallframe(self, x, y, reset=True):
        self.callm("wf", "static", "WallFrame", [("i32", x), ("i32", y), ("bool", reset)], static_type="Terraria.Framing")
    def section(self, sx, sy):
        self.callm("sec", "static", "SectionTileFrame", [("i32", sx), ("i32", sy), ("i32", sx), ("i32", sy)], static_type="Terraria.WorldGen")

def cells2(raw, x0, y0, x1, y1):
    out, k = {}, 0
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            t, fl, sl, liq, lt, fx, fy, w, wfx, wfy, fn, wfn, col, wcol = CELL.unpack_from(raw, k * 24); k += 1
            out[(x, y)] = dict(type=t, active=bool(fl & 1), half=bool(fl & 2), inActive=bool(fl & 4), actuator=bool(fl & 8),
                               null=bool(fl & 128), slope=sl, liquid=liq, liquidType=lt, frameX=fx, frameY=fy, wall=w,
                               wallFrameX=wfx, wallFrameY=wfy, frameNumber=fn, wallFrameNumber=wfn, color=col, wallColor=wcol)
    return out
