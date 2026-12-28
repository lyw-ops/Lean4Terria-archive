"""NPC.SetWorldSpecificMonstersByWorldID for a world file's worldID and for 0 (the g02-world-id-zero mutant).
usage: cavern_types.py WORLD.wld"""
import struct, sys

class UnifiedRandom:  # .NET System.Random (Knuth subtractive), as Terraria.Utilities.UnifiedRandom
    def __init__(self, seed):
        MBIG, MSEED = 2147483647, 161803398
        sa = [0] * 56
        subtraction = 2147483647 if seed == -2147483648 else abs(seed)
        mj = MSEED - subtraction
        sa[55] = mj
        mk = 1
        for i in range(1, 55):
            ii = (21 * i) % 55
            sa[ii] = mk
            mk = mj - mk
            if mk < 0: mk += MBIG
            mj = sa[ii]
        for k in range(1, 5):
            for i in range(1, 56):
                sa[i] -= sa[1 + (i + 30) % 55]
                if sa[i] < 0: sa[i] += MBIG
        self.sa, self.inext, self.inextp = sa, 0, 21
    def internal(self):
        MBIG = 2147483647
        self.inext = 1 if self.inext + 1 >= 56 else self.inext + 1
        self.inextp = 1 if self.inextp + 1 >= 56 else self.inextp + 1
        r = self.sa[self.inext] - self.sa[self.inextp]
        if r == MBIG: r -= 1
        if r < 0: r += MBIG
        self.sa[self.inext] = r
        return r
    def sample(self):
        return self.internal() * (1.0 / 2147483647)
    def next(self, lo, hi=None):
        if hi is None: lo, hi = 0, lo
        return lo + int(self.sample() * (hi - lo))

def cavern(world_id):
    r = UnifiedRandom(world_id)
    a = r.next(3); b = r.next(3)
    while a == b: a = r.next(3)
    out = []
    for row in range(2):
        kind = b if row == 1 else a
        lo, hi = {0: (494, 496), 1: (496, 498), 2: (498, 507)}[kind]
        out.append([r.next(lo, hi) for _ in range(3)])
    return out

def read_string(d, o):
    n = 0; shift = 0
    while True:
        c = d[o]; o += 1
        n |= (c & 0x7f) << shift; shift += 7
        if c < 0x80: break
    return d[o:o + n].decode('utf-8'), o + n

def world_id(path):
    d = open(path, 'rb').read()
    version = struct.unpack_from('<i', d, 0)[0]
    o = 4 + 8 + 4 + 8
    nsec = struct.unpack_from('<h', d, o)[0]; o += 2
    ptrs = struct.unpack_from('<%di' % nsec, d, o)
    o = ptrs[0]
    name, o = read_string(d, o)
    seed, o = read_string(d, o)
    o += 8          # worldGenVersion
    o += 16         # guid
    wid, = struct.unpack_from('<i', d, o)
    left, right, top, bottom, maxY, maxX = struct.unpack_from('<6i', d, o + 4)
    return version, name, seed, wid, maxX, maxY

if __name__ == '__main__':
    v, name, seed, wid, mx, my = world_id(sys.argv[1])
    print('version', v, 'name', name, 'seed', seed, 'worldID', wid, 'size', mx, my)
    print('cavernMonsterType[a][b] real :', cavern(wid))
    print('cavernMonsterType[a][b] id 0 :', cavern(0))
