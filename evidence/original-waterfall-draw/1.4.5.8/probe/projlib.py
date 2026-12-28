"""Projectile snapshots (bit-exact, op 81/82) and Session hooks for bank projectiles (Money Trough 525, Void Lens 734,
Chester 960)."""
from uilib import *
from hostio import KIND, FMT
PF = [("active", "bool"), ("type", "i32"), ("position", "vec2"), ("velocity", "vec2"), ("width", "i32"), ("height", "i32"),
      ("alpha", "i32"), ("timeLeft", "i32"), ("owner", "i32"), ("direction", "i32"), ("spriteDirection", "i32"),
      ("rotation", "f32"), ("frame", "i32"), ("frameCounter", "i32"), ("tileCollide", "bool"), ("aiStyle", "i32"),
      ("scale", "f32"), ("penetrate", "i32"), ("friendly", "bool"), ("hide", "bool")]
def regfield(s, tag, field, kind):
    s.b += bytes([81]) + bstr(field) + bytes([KIND[kind]]); s.plan.append((tag, FMT[kind]))
def regfarr(s, tag, field, idx, kind):
    s.b += bytes([82]) + bstr(field) + struct.pack("<i", idx) + bytes([KIND[kind]]); s.plan.append((tag, FMT[kind]))
def proj_reg(s, i): sf2reg(s, "Terraria.Main", "projectile"); regidx(s, i)
def proj_snap(s, tag, i):
    for f, k in PF: proj_reg(s, i); regfield(s, "%s.%s" % (tag, f), f, k)
    for a in ("ai", "localAI"):
        for k in range(3): proj_reg(s, i); regfarr(s, "%s.%s%d" % (tag, a, k), a, k, "f32")
def bits(x): return struct.unpack("<I", struct.pack("<f", x))[0]
def parse_proj(r, tag):
    o = {}
    for f, k in PF:
        v = r["%s.%s" % (tag, f)]
        o[f] = list(v) if k == "vec2" else v
        if k in ("vec2",): o[f + "_bits"] = ["%08x" % bits(x) for x in v]
        if k == "f32": o[f + "_bits"] = "%08x" % bits(v)
    for a in ("ai", "localAI"):
        o[a] = [r["%s.%s%d" % (tag, a, k)] for k in range(3)]; o[a + "_bits"] = ["%08x" % bits(x) for x in o[a]]
    return o
