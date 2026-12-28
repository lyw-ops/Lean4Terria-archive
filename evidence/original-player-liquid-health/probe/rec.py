"""Record stream shared by the vanilla probe and the Lean replay (little endian).
  b"LIQ1", then records:
    u16 tagLen, tag (utf-8)
    i32 nCells, nCells x (i32 x, i32 y, i32 v)       v = liquid | type bits<<8 | skip<<10 | checking<<11 |
                                                     active<<12 | half<<13 | inActive<<14 | slope<<15 | tile type<<18
    i32 nQueue (-1: not recorded), nQueue x (x, y, kill, delay); i32 nBuffer, nBuffer x (x, y)
    i32 nStatics, statics (numLiquid, wetCounter, stuckCount, stuckAmount, panicCounter, numLiquidBuffer, quickFall)
    i32 draws (-1: not recorded), i32 extra (-1: none; settle: loop count)
"""
import struct, gzip

def unpack(v):
    return dict(liquid=v & 255, kind=v >> 8 & 3, skip=v >> 10 & 1, checking=v >> 11 & 1, active=v >> 12 & 1,
                half=v >> 13 & 1, inActive=v >> 14 & 1, slope=v >> 15 & 7, type=v >> 18)

def write(path, records):
    with (gzip.open(path, "wb", 3) if path.endswith(".gz") else open(path, "wb")) as f:
        f.write(b"LIQ1")
        for r in records:
            t = r["tag"].encode()
            f.write(struct.pack("<H", len(t)) + t)
            cells = r.get("cells", [])
            f.write(struct.pack("<i", len(cells)))
            for c in cells: f.write(struct.pack("<iii", *c))
            q = r.get("queue")
            if q is None: f.write(struct.pack("<i", -1))
            else:
                f.write(struct.pack("<i", len(q) // 4) + struct.pack("<%di" % len(q), *q))
                b = r["buffer"]; f.write(struct.pack("<i", len(b) // 2) + struct.pack("<%di" % len(b), *b))
            st = r.get("statics", [])
            f.write(struct.pack("<i", len(st)) + struct.pack("<%di" % len(st), *st))
            f.write(struct.pack("<ii", r.get("draws", -1), r.get("extra", -1)))

def read(path):
    data = (gzip.open(path, "rb") if path.endswith(".gz") else open(path, "rb")).read()
    assert data[:4] == b"LIQ1", path
    p, out = 4, []
    while p < len(data):
        n = struct.unpack_from("<H", data, p)[0]; p += 2
        tag = data[p:p + n].decode(); p += n
        nc = struct.unpack_from("<i", data, p)[0]; p += 4
        cells = [struct.unpack_from("<iii", data, p + 12 * i) for i in range(nc)]; p += 12 * nc
        nq = struct.unpack_from("<i", data, p)[0]; p += 4
        q = b = None
        if nq >= 0:
            q = list(struct.unpack_from("<%di" % (4 * nq), data, p)); p += 16 * nq
            nb = struct.unpack_from("<i", data, p)[0]; p += 4
            b = list(struct.unpack_from("<%di" % (2 * nb), data, p)); p += 8 * nb
        ns = struct.unpack_from("<i", data, p)[0]; p += 4
        st = list(struct.unpack_from("<%di" % ns, data, p)); p += 4 * ns
        draws, extra = struct.unpack_from("<ii", data, p); p += 8
        out.append(dict(tag=tag, cells=cells, queue=q, buffer=b, statics=st, draws=draws, extra=extra))
    return out

def net_seed(seed):
    MBIG = 2147483647
    sub = MBIG if seed == -2147483648 else abs(seed)
    mj = 161803398 - sub
    sa = [0] * 56; sa[55] = mj; mk = 1
    for i in range(1, 55):
        ii = (21 * i) % 55; sa[ii] = mk; mk = mj - mk
        if mk < 0: mk += MBIG
        mj = sa[ii]
    for _ in range(4):
        for i in range(1, 56):
            sa[i] -= sa[1 + (i + 30) % 55]
            if sa[i] < 0: sa[i] += MBIG
    return sa

def draws(inext, a, b, cap=200000):
    """(InternalSample count taking SeedArray a with cursor inext to b, new cursor)"""
    seed = list(a)
    if seed == list(b): return 0, inext
    inextp = (inext + 21 - 1) % 55 + 1
    for n in range(1, cap + 1):
        inext = inext + 1 if inext < 55 else 1
        inextp = inextp + 1 if inextp < 55 else 1
        r = seed[inext] - seed[inextp]
        if r == 2147483647: r -= 1
        if r < 0: r += 2147483647
        seed[inext] = r
        if seed == list(b): return n, inext
    return None, inext
