#!/usr/bin/env python3
"""Width/height of an LZX-compressed XNB Texture2D (Terraria 1.4.5.8 Content/Images), read only.
Same method as native/desktop.c: wrap the XNB's 32 KiB LZX frames in an in-memory single-file cabinet and let
libarchive expand it.  usage: xnb_size.py Item_24 Item_3507 ..."""
import sys, struct, ctypes, os
C = os.path.expanduser("~/Library/Application Support/Steam/steamapps/common/Terraria/Terraria.app/Contents/Resources/Content/Images")
la = ctypes.CDLL("/usr/lib/libarchive.2.dylib")
la.archive_read_new.restype = ctypes.c_void_p
for f in ("archive_read_support_format_cab", "archive_read_free"): getattr(la, f).argtypes = [ctypes.c_void_p]
la.archive_read_open_memory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t]
la.archive_read_next_header.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p)]
la.archive_read_data.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t]; la.archive_read_data.restype = ctypes.c_ssize_t
def expand(data, expected):
    head, folder, entry = 36, 8, 22; start = head + folder + entry; body = bytearray(); frames = 0; got = 0
    while len(data) >= 2 and got < expected:
        explicit = data[0] == 255; h = 5 if explicit else 2
        plain = struct.unpack(">H", data[1:3])[0] if explicit else 32768
        packed = struct.unpack(">H", data[h - 2:h])[0]
        body += struct.pack("<IHH", 0, packed, plain) + data[h:h + packed]
        got += plain; data = data[h + packed:]; frames += 1
    cab = bytearray(start) + body
    cab[0:4] = b"MSCF"; struct.pack_into("<I", cab, 8, len(cab)); struct.pack_into("<I", cab, 16, head + folder)
    cab[24] = 3; cab[25] = 1; struct.pack_into("<HH", cab, 26, 1, 1)
    struct.pack_into("<IHH", cab, head, start, frames, (16 << 8) | 3)
    struct.pack_into("<I", cab, head + folder, expected); cab[head + folder + 16:head + folder + 22] = b"entry\0"
    a = la.archive_read_new(); la.archive_read_support_format_cab(a)
    buf = ctypes.create_string_buffer(bytes(cab), len(cab))
    assert la.archive_read_open_memory(a, buf, len(cab)) == 0
    e = ctypes.c_void_p(); assert la.archive_read_next_header(a, ctypes.byref(e)) == 0
    out = ctypes.create_string_buffer(expected); n = la.archive_read_data(a, out, expected); la.archive_read_free(a)
    return out.raw[:n]
def varint(b, p):
    v = s = 0
    while True:
        c = b[p]; p += 1; v |= (c & 127) << s; s += 7
        if c < 128: return v, p
for name in sys.argv[1:]:
    raw = open(os.path.join(C, name + ".xnb"), "rb").read()
    expected = struct.unpack_from("<I", raw, 10)[0]
    d = expand(raw[14:], expected)
    n, p = varint(d, 0); ln, p = varint(d, p); p += ln + 4; _, p = varint(d, p); _, p = varint(d, p)
    fmt, w, h = struct.unpack_from("<III", d, p)
    print(name, w, h)
