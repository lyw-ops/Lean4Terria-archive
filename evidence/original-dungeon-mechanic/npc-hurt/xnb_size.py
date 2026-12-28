"""Read-only width and height of original XNB textures (LZX frames re-wrapped as a CAB for bsdtar).

usage: xnb_size.py OUT.json NAME...   (names under Content/Images, e.g. NPC_71 Item_327)
"""
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from safeio import RESOURCES, ROOT, exclusive, regular


def cabinet(payload, expected):
    frames, data, expanded = [], payload, 0
    while len(data) >= 2 and expanded < expected:
        explicit = data[0] == 255
        header = 5 if explicit else 2
        plain = struct.unpack(">H", data[1:3])[0] if explicit else 32768
        packed = struct.unpack(">H", data[header - 2:header])[0]
        frames.append(struct.pack("<IHH", 0, packed, plain) + data[header:header + packed])
        expanded += plain
        data = data[header + packed:]
    body = b"".join(frames)
    start = 36 + 8 + 22
    head = bytearray(start)
    head[0:4] = b"MSCF"
    struct.pack_into("<I", head, 8, start + len(body))
    struct.pack_into("<I", head, 16, 44)
    head[24], head[25] = 3, 1
    struct.pack_into("<HH", head, 26, 1, 1)
    struct.pack_into("<IHH", head, 36, start, len(frames), (16 << 8) | 3)
    struct.pack_into("<I", head, 44, expanded)
    head[60:66] = b"entry\0"
    return bytes(head) + body


def size(name):
    path = regular(RESOURCES / "Content/Images" / f"{name}.xnb")
    raw = path.read_bytes()
    assert raw[:4] == b"XNBw" and raw[4] == 5 and struct.unpack("<I", raw[6:10])[0] == len(raw)
    if raw[5] & 0x80:
        expected = struct.unpack("<I", raw[10:14])[0]
        with tempfile.TemporaryDirectory(dir=Path(tempfile.gettempdir())) as tmp:
            cab = Path(tmp) / "entry.cab"
            cab.write_bytes(cabinet(raw[14:], expected))
            plain = subprocess.run(["/usr/bin/bsdtar", "-xOf", str(cab)], check=True,
                                   capture_output=True, stdin=subprocess.DEVNULL).stdout
        assert len(plain) == expected
    else:
        plain = raw[10:]
    p = 0

    def uleb():
        nonlocal p
        value = shift = 0
        while True:
            b = plain[p]
            p += 1
            value |= (b & 0x7F) << shift
            shift += 7
            if not b & 0x80:
                return value

    assert uleb() == 1
    n = uleb()
    assert plain[p:p + n].startswith(b"Microsoft.Xna.Framework.Content.Texture2DReader")
    p += n + 4
    assert uleb() == 0 and uleb() == 1
    fmt, width, height, mips, count = struct.unpack_from("<IIIII", plain, p)
    assert fmt == 0 and count == width * height * 4
    return dict(path=str(path), sha256=hashlib.sha256(raw).hexdigest(), width=width, height=height)


if __name__ == "__main__":
    out = Path(sys.argv[1]).resolve()
    assert out.is_relative_to(ROOT)
    exclusive(out, (json.dumps({name: size(name) for name in sys.argv[2:]}, indent=2) + "\n").encode())
    print(out.read_text())
