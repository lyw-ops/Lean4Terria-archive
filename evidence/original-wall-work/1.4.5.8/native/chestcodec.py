#!/usr/bin/env python3
"""Independent (stdlib-only) codec for the chest section of a Terraria 1.4.5.8 .wld (file version >= 294, here 326),
written from the IL of WorldFile.SaveChests / LoadChests.

  section (starts at file-header pointer[2], ends at pointer[3]):
    i16  count                           number of chests written (only chests that passed SaveChests' tile check)
    count x chest:
      i32  x, i32 y                      top-left tile of the 2x2 container
      str  name                          BinaryWriter string: 7-bit varint byte length + UTF-8
      i32  maxItems                      (40 for normal chests; Chest.Resize on load)
      maxItems x slot:
        i16  stack                       0 = empty (also written for items in ItemID.Sets.ItemsThatShouldNotBeInInventory)
        if stack > 0:  i32 netID, u8 prefix
  (load also accepts stack < 0 -> reads netID+prefix, stack := 1; never written by SaveChests)

usage: chestcodec.py decode <world.wld> [out.json]     -> JSON (format lean4terria-wld-chests-v1)
       chestcodec.py roundtrip <world.wld>             -> re-encode the decoded JSON, compare with the file bytes
       chestcodec.py encode <in.json>                  -> section bytes to stdout (hex length only)"""
import sys, struct, json, hashlib

def header_pointers(d):
    # FileMetadata/format header of version >= 140: i32 version, u64 magic+type, u32 revision, u64 favorite,
    # i16 nSections, nSections x i32 pointer, i16 nTileMasks, bit array  (see save/REPORT.md)
    ver = struct.unpack_from("<i", d, 0)[0]
    n = struct.unpack_from("<h", d, 24)[0]
    ptr = list(struct.unpack_from("<%di" % n, d, 26))
    return ver, ptr

def rstr(d, p):
    k = sh = 0
    while True:
        b = d[p]; p += 1; k |= (b & 0x7F) << sh; sh += 7
        if not b & 0x80: break
    return d[p:p + k].decode("utf-8"), p + k

def wstr(s):
    b = s.encode("utf-8"); n = len(b); out = bytearray()
    while True:
        c = n & 0x7F; n >>= 7
        out.append(c | (0x80 if n else 0))
        if not n: break
    return bytes(out) + b

def decode_section(d, p, end=None):
    start = p
    count = struct.unpack_from("<h", d, p)[0]; p += 2
    chests = []
    for i in range(count):
        x, y = struct.unpack_from("<ii", d, p); p += 8
        name, p = rstr(d, p)
        maxi = struct.unpack_from("<i", d, p)[0]; p += 4
        slots = []
        for k in range(maxi):
            st = struct.unpack_from("<h", d, p)[0]; p += 2
            if st != 0:
                t, pre = struct.unpack_from("<iB", d, p); p += 5
                slots.append(dict(slot=k, stack=st, type=t, prefix=pre))
        chests.append(dict(file_index=i, x=x, y=y, name=name, maxItems=maxi, items=slots))
    if end is not None: assert p == end, (p, end)
    return dict(count=count, chests=chests, section_bytes=p - start)

def encode_section(j):
    out = bytearray(struct.pack("<h", len(j["chests"])))
    for c in j["chests"]:
        out += struct.pack("<ii", c["x"], c["y"]) + wstr(c["name"]) + struct.pack("<i", c["maxItems"])
        by = {it["slot"]: it for it in c["items"]}
        for k in range(c["maxItems"]):
            it = by.get(k)
            out += struct.pack("<h", it["stack"]) + struct.pack("<iB", it["type"], it["prefix"]) if it else struct.pack("<h", 0)
    return bytes(out)

def decode_file(path):
    d = open(path, "rb").read()
    ver, ptr = header_pointers(d)
    assert ver >= 294, "pre-294 layout (global i16 itemsPerChest) not handled"
    j = decode_section(d, ptr[2], ptr[3])
    j.update(format="lean4terria-wld-chests-v1", file=path, sha256=hashlib.sha256(d).hexdigest(), version=ver,
             section_offset=ptr[2], section_end=ptr[3])
    return j, d

if __name__ == "__main__":
    cmd, arg = sys.argv[1], sys.argv[2]
    if cmd == "decode":
        j, _ = decode_file(arg)
        txt = json.dumps(j, indent=1, ensure_ascii=False)
        if len(sys.argv) > 3: open(sys.argv[3], "w").write(txt)
        print("version %d, %d chests, section [%d,%d) %d bytes" % (j["version"], j["count"], j["section_offset"], j["section_end"], j["section_bytes"]))
    elif cmd == "roundtrip":
        j, d = decode_file(arg)
        enc = encode_section(j)
        same = enc == d[j["section_offset"]:j["section_end"]]
        print("re-encoded %d bytes, identical to file section: %s" % (len(enc), same)); sys.exit(0 if same else 1)
    elif cmd == "encode":
        sys.stdout.write("%d bytes\n" % len(encode_section(json.load(open(arg)))))
