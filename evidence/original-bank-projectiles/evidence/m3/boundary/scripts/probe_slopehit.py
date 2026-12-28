"""Vanilla Collision.TileCollision / SlopeCollision on the eb_far_fly frame-140 input (Chester at the slope (2019,295))."""
import struct
from projlib import *
def f(b): return struct.unpack("<f", struct.pack("<I", b))[0]
s = CStream(); setup_native(s, [], 2055, 296)
pos = (f(0x46fc7a27), f(0x459328cd)); vel = (f(0xbf3e313e), f(0x40900001))   # after AI: vy = 4.1 + 0.4
for tag, ft in (("tc_hoik", (False, False, 1, True, False, True)), ("tc_plain", (False, False, 1, False, False, False))):
    s.b += bytes([3]) + struct.pack("<ffffii??i???", pos[0], pos[1], vel[0], vel[1], 20, 20, *ft); s.plan.append((tag, "<ff8?"))
s.b += bytes([4]) + struct.pack("<ffffiif??", pos[0], pos[1], vel[0], vel[1], 20, 20, 0.0, True, False); s.plan.append(("sc", "<ffff8?"))
res, _ = run_named("probe_slopehit", s)
for t, v in res: print(t, v)
