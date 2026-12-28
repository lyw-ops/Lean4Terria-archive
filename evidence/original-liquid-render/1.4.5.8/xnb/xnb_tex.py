#!/usr/bin/env python3
"""Read a Texture2D XNB from the local Terraria install (read-only) the way native/desktop.c does:
LZX frames re-wrapped as a single-file cabinet and expanded by the system libarchive (bsdtar).
usage: xnb_tex.py <Content/Images dir> <name> ...   -> name width height format  (and RGBA via load())"""
import os, struct, subprocess, sys, tempfile
def v7(b, i):
    r = s = 0
    while True:
        c = b[i]; i += 1; r |= (c & 0x7F) << s; s += 7
        if c < 0x80: return r, i
def expand(raw):
    assert raw[:3] == b"XNB" and raw[4] == 5
    if not raw[5] & 0x80: return raw[10:]
    plain = struct.unpack_from("<I", raw, 10)[0]; data = raw[14:]
    frames, out, expanded, i = 0, bytearray(), 0, 0
    while i + 2 <= len(data) and expanded < plain:
        explicit = data[i] == 255; h = 5 if explicit else 2
        p = struct.unpack_from(">H", data, i + 1)[0] if explicit else 32768
        k = struct.unpack_from(">H", data, i + h - 2)[0]
        out += struct.pack("<IHH", 0, k, p) + data[i + h:i + h + k]
        i += h + k; expanded += p; frames += 1
    start = 36 + 8 + 22
    cab = bytearray(start) + out
    cab[0:4] = b"MSCF"; struct.pack_into("<I", cab, 8, len(cab)); struct.pack_into("<I", cab, 16, 44)
    cab[24], cab[25] = 3, 1; struct.pack_into("<HH", cab, 26, 1, 1)
    struct.pack_into("<IHH", cab, 36, start, frames, (16 << 8) | 3)
    struct.pack_into("<I", cab, 44, plain); cab[44 + 16:44 + 22] = b"entry\0"
    with tempfile.NamedTemporaryFile(suffix=".cab") as f:
        f.write(cab); f.flush()
        return subprocess.run(["bsdtar", "-xOf", f.name], check=True, capture_output=True).stdout
def load(images, name):
    b = expand(open(os.path.join(images, name + ".xnb"), "rb").read())
    n, i = v7(b, 0)
    for _ in range(n):
        L, i = v7(b, i); i += L + 4
    _, i = v7(b, i); _, i = v7(b, i)
    fmt, w, h, mips, size = struct.unpack_from("<iiiii", b, i)
    return w, h, fmt, b[i + 20:i + 20 + size]
if __name__ == "__main__":
    for n in sys.argv[2:]:
        w, h, fmt, _ = load(sys.argv[1], n); print(n, w, h, fmt)
