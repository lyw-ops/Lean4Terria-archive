#!/usr/bin/env python3
"""Command-stream builder / runner / decoder for Probe.exe (v3).  Stdlib only."""
import os
import struct
import subprocess
import sys

KIND = {"bool": 0, "i32": 1, "f32": 2, "vec2": 3, "u8": 4, "f64": 6}
FMT = {"bool": "<?", "i32": "<i", "f32": "<f", "u8": "<B", "vec2": "<ff", "f64": "<d"}
TARGET = {"player": 0, "Main": 1, "Collision": 2, "mount": 3}


def f32(x):
    return struct.unpack("<f", struct.pack("<f", x))[0]


def bits(x):
    return "0x%08x" % struct.unpack("<I", struct.pack("<f", x))[0]


def bstr(s):
    b = s.encode("utf-8")
    n, out = len(b), bytearray()
    while True:                       # BinaryReader 7-bit encoded length
        out.append((n & 0x7F) | (0x80 if n > 0x7F else 0))
        n >>= 7
        if not n:
            break
    return bytes(out) + b


class Stream:
    """Builds the command bytes and remembers how to decode the result bytes."""

    def __init__(self):
        self.b = bytearray()
        self.plan = []            # (tag, decoder-format or snapshot marker)
        self.snap_fields = None

    def info(self):
        self.b += bytes([8]); self.plan.append(("info", "<iif"))

    def init(self):
        self.b += bytes([1]); self.plan.append(("init", "<B"))

    def fill(self, x0, y0, x1, y1):
        self.b += bytes([35]) + struct.pack("<4i", x0, y0, x1, y1)

    def tile(self, t):
        self.b += bytes([2]) + struct.pack("<iiH??B?hh", t["x"], t["y"], t["type"], t.get("active", True),
                                           t.get("halfBrick", False), t.get("slope", 0), t.get("inActive", False),
                                           t.get("frameX", 0), t.get("frameY", 0))

    def reset_flags(self):
        self.b += bytes([9])

    def new_player(self):
        self.b += bytes([20])

    def register(self, index):
        self.b += bytes([44]) + struct.pack("<i", index)

    def setf(self, target, name, kind, value):
        self.b += bytes([21, TARGET[target]]) + bstr(name) + bytes([KIND[kind]])
        self.b += struct.pack(FMT[kind], *value) if kind == "vec2" else struct.pack(FMT[kind], value)

    def getf(self, tag, target, name, kind):
        self.b += bytes([22, TARGET[target]]) + bstr(name) + bytes([KIND[kind]])
        self.plan.append((tag, FMT[kind]))

    def defsnap(self, fields):
        """fields: list of (target, name, kind)"""
        self.snap_fields = list(fields)
        self.b += bytes([40, len(fields)])
        for target, name, kind in fields:
            self.b += bytes([TARGET[target]]) + bstr(name) + bytes([KIND[kind]])

    def snap(self, tag):
        self.b += bytes([41]); self.plan.append((tag, ("snap", tuple(self.snap_fields))))

    def call0(self, name):
        self.b += bytes([42]) + bstr(name)

    def calli(self, name, arg):
        self.b += bytes([43]) + bstr(name) + struct.pack("<i", arg)

    def callstatic(self, type_name, method):
        self.b += bytes([45]) + bstr(type_name + ", TerrariaServer") + bstr(method)

    def new_main(self):
        self.b += bytes([46])

    def callmain(self, method):
        self.b += bytes([47]) + bstr(method)

    def set_world(self, path):
        self.b += bytes([48]) + bstr(path)

    def spawn(self, context=1):
        self.b += bytes([49]) + struct.pack("<i", context)

    def dump_tiles(self, tag, x0, y0, x1, y1):
        self.b += bytes([50]) + struct.pack("<4i", x0, y0, x1, y1)
        self.plan.append((tag, ("raw", (x1 - x0 + 1) * (y1 - y0 + 1) * 12)))

    def dump_arr(self, tag, type_name, field, elem):
        self.b += bytes([51]) + bstr(type_name + ", TerrariaServer") + bstr(field) + bytes([0 if elem == "bool" else 1])
        self.plan.append((tag, ("arr", elem)))

    def dry(self, ft, ip):
        self.b += bytes([30]) + struct.pack("<??", ft, ip)

    def sloping(self, ft, ip):
        self.b += bytes([31]) + struct.pack("<??", ft, ip)

    def slopedown(self):
        self.b += bytes([32])

    def tickvel(self, vx, add, cap):
        self.b += bytes([38]) + struct.pack("<fff", vx, add, cap)

    def end(self):
        return bytes(self.b) + bytes([0])

    def decode(self, data):
        out, p = [], 0
        for tag, fmt in self.plan:
            if isinstance(fmt, tuple) and fmt[0] == "snap":
                st = {}
                for target, name, kind in fmt[1]:
                    key = name if target == "player" else target + "." + name
                    if kind == "vec2":
                        raw = struct.unpack_from("<II", data, p)
                        st[key] = list(struct.unpack_from("<ff", data, p))
                        st[key + "_bits"] = ["0x%08x" % r for r in raw]
                        p += 8
                    elif kind == "f32":
                        raw = struct.unpack_from("<I", data, p)[0]
                        st[key] = struct.unpack_from("<f", data, p)[0]
                        st[key + "_bits"] = "0x%08x" % raw
                        p += 4
                    else:
                        st[key] = struct.unpack_from(FMT[kind], data, p)[0]
                        p += struct.calcsize(FMT[kind])
                out.append((tag, st))
            elif isinstance(fmt, tuple) and fmt[0] == "raw":
                out.append((tag, data[p:p + fmt[1]]))
                p += fmt[1]
            elif fmt == "items":
                n = struct.unpack_from("<i", data, p)[0]
                p += 4
                out.append((tag, list(struct.iter_unpack("<ii", data[p:p+8*n]))))
                p += 8*n
            elif isinstance(fmt, tuple) and fmt[0] == "arr":
                n = struct.unpack_from("<i", data, p)[0]
                p += 4
                if fmt[1] == "bool":
                    out.append((tag, [i for i in range(n) if data[p + i]] + [("len", n)]))
                    p += n
                else:
                    out.append((tag, list(struct.unpack_from("<%di" % n, data, p)) + [("len", n)]))
                    p += 4 * n
            else:
                v = struct.unpack_from(fmt, data, p)
                p += struct.calcsize(fmt)
                out.append((tag, v if len(v) > 1 else v[0]))
        assert p == len(data), (p, len(data))
        return out


def run_host(host, osx, work, name, stream_bytes, check=True):
    host, osx, work = (os.path.abspath(x) for x in (host, osx, work))
    cmd, out, save = [os.path.join(work, name + e) for e in (".cmd.bin", ".res.bin", ".save")]
    home = os.path.join(work, "home")
    for d in (save, home):
        os.makedirs(d, exist_ok=True)
    with open(cmd, "wb") as f:
        f.write(stream_bytes)
    if os.path.exists(out):
        os.remove(out)
    macos = os.path.join(host, "Probe.app", "Contents", "MacOS")
    env = {"DYLD_LIBRARY_PATH": osx, "PATH": "/usr/bin:/bin", "TMPDIR": home}
    p = subprocess.run([os.path.join(macos, "Probe.bin.osx"), cmd, out, save], cwd=macos, env=env,
                       stdin=subprocess.DEVNULL, capture_output=True, timeout=900)
    log = p.stdout.decode("utf-8", "replace") + p.stderr.decode("utf-8", "replace")
    ok = p.returncode == 0 and os.path.exists(out)
    if check and not ok:
        sys.stderr.write(log[:8000])
        sys.exit("host failed (rc=%s)" % p.returncode)
    return (open(out, "rb").read() if os.path.exists(out) else b""), log, ok
