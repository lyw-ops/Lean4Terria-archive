import struct
from droplib import *
TARGET.update({"rng": 9})

class PStream(DStream):
    def getf_idx(self, tag, target, name, index):
        self.b += bytes([22, TARGET[target]]) + bstr(name) + bytes([5]) + struct.pack("<i", index)
        self.plan.append((tag, "<i"))
    def rng_state(self, tag):
        for k in range(56): self.getf_idx(tag + ".seed%d" % k, "rng", "SeedArray", k)
    def setwall(self, x, y, w):
        self.b += bytes([63]) + struct.pack("<iiH", x, y, w)

def collect_rng(res):
    """fold consecutive *.seed0..55 decoded entries into [56 ints]"""
    out = []
    i = 0
    while i < len(res):
        tag, v = res[i]
        if tag.endswith(".seed0"):
            out.append([res[i + k][1] for k in range(56)]); i += 56
        else:
            i += 1
    return out

def draws_between(inext, a, b, cap=20000):
    """(n, inext') : exact number of UnifiedRandom.InternalSample calls taking SeedArray a (cursor inext) to b"""
    seed = list(a)
    if seed == list(b): return 0, inext
    for n in range(1, cap + 1):
        x = inext + 1
        if x > 55: x = 1
        y = x + 21
        if y > 55: y -= 55
        r = seed[x] - seed[y]
        if r == 2147483647: r -= 1
        if r < 0: r += 2147483647
        seed[x] = r; inext = x
        if seed == list(b): return n, inext
    return None, inext
