#!/usr/bin/env python3
"""Byte-annotated dump of one chest record of a .wld chest section (test vector for an independent decoder).
usage: annotate.py <world.wld> <file_index> [max_slots]"""
import sys, struct, json
import chestcodec as C
d = open(sys.argv[1], "rb").read(); want = int(sys.argv[2]); nmax = int(sys.argv[3]) if len(sys.argv) > 3 else 12
ver, ptr = C.header_pointers(d); p = ptr[2]
rows = [dict(offset=p, hex=d[p:p + 2].hex(), field="i16 count", value=struct.unpack_from("<h", d, p)[0])]
n = rows[0]["value"]; p += 2
for i in range(n):
    start = p; x, y = struct.unpack_from("<ii", d, p); p += 8; name, q = C.rstr(d, p); nb = d[p:q]; p = q
    maxi = struct.unpack_from("<i", d, p)[0]; p += 4; slots = []
    for k in range(maxi):
        s0 = p; st = struct.unpack_from("<h", d, p)[0]; p += 2
        if st != 0: t, pre = struct.unpack_from("<iB", d, p); p += 5; slots.append((s0, d[s0:p].hex(), "slot %d: i16 stack=%d, i32 type=%d, u8 prefix=%d" % (k, st, t, pre)))
        else: slots.append((s0, d[s0:p].hex(), "slot %d: i16 stack=0 (empty)" % k))
    if i == want:
        rows.append(dict(offset=start, hex=d[start:start + 8].hex(), field="i32 x, i32 y", value=[x, y]))
        rows.append(dict(offset=start + 8, hex=nb.hex(), field="string name (7-bit length + UTF-8)", value=name))
        rows.append(dict(offset=start + 8 + len(nb), hex=d[start + 8 + len(nb):start + 12 + len(nb)].hex(), field="i32 maxItems", value=maxi))
        rows += [dict(offset=o, hex=h, field=f) for o, h, f in slots[:nmax]]
        rows.append(dict(note="%d more slots, record ends at %d (%d bytes)" % (maxi - nmax, p, p - start)))
        break
print(json.dumps(dict(file=sys.argv[1], version=ver, section_offset=ptr[2], chest=want, rows=rows), indent=1, ensure_ascii=False))
