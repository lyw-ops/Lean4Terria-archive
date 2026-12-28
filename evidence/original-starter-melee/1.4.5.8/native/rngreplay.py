#!/usr/bin/env python3
"""Replay UnifiedRandom (Terraria 1.4.5.8) from a recorded SeedArray/inext and list the samples of one tick.
usage: rngreplay.py <tree_*.json> <tick>"""
import sys, json
MAXI = 2147483647
class URand:
    def __init__(s, seed, inext): s.seed, s.inext = list(seed), inext
    def internal(s):
        x = s.inext + 1
        if x > 55: x = 1
        y = x + 21
        if y > 55: y -= 55
        r = s.seed[x] - s.seed[y]
        if r == MAXI: r -= 1
        if r < 0: r += MAXI
        s.seed[x] = r; s.inext = x; return r
    def sample(s): return s.internal() * 4.656612875245797e-10
    def next(s, a, b=None):
        if b is None: return int(s.sample() * a)
        return int(s.sample() * (b - a)) + a
if __name__ == "__main__":
    c = json.load(open(sys.argv[1])); t = c["ticks"][int(sys.argv[2]) - 1]
    st = t["players_stream_state_before"]; n = t["rng_draws_players_stage"]
    r = URand(st["SeedArray"], st["inext"])
    raw = [r.sample() for _ in range(n)]
    print("tick", t["t"], "draws", n)
    for i, v in enumerate(raw):
        print("%2d  s=%.6f  N2=%d N3=%d N35=%2d  vx=%+.1f vy=%+.1f" % (i, v, int(v * 2), int(v * 3), int(v * 35), (int(v * 61) - 30) * 0.1, (int(v * 25) - 40) * 0.1))
