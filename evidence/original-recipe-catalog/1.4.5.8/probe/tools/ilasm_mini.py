#!/usr/bin/env python3
"""Tiny managed-PE emitter (ECMA-335) - just enough to build a console .exe with
one static class of static methods that reference other assemblies.  Stdlib only.

There is no C# compiler / ilasm on this machine, so the collision host is
assembled directly from IL opcodes with this module.
"""
import struct


def cuint(n):
    if n < 0x80:
        return bytes([n])
    if n < 0x4000:
        return bytes([0x80 | (n >> 8), n & 0xFF])
    return bytes([0xC0 | (n >> 24), (n >> 16) & 0xFF, (n >> 8) & 0xFF, n & 0xFF])


# element types
VOID, BOOL, CHAR, I1, U1, I2, U2, I4, U4, I8, U8, R4, R8, STRING = (bytes([i]) for i in range(1, 15))
OBJECT = b"\x1c"


def szarray(t):
    return b"\x1d" + t


def msig(ret, params=(), hasthis=False):
    return bytes([0x20 if hasthis else 0x00]) + cuint(len(params)) + ret + b"".join(params)


def fsig(t):
    return b"\x06" + t


def lsig(types):
    return b"\x07" + cuint(len(types)) + b"".join(types)


class IL:
    """Instruction buffer with labels; all branches use the 4-byte form."""
    BR = {"br": 0x38, "brfalse": 0x39, "brtrue": 0x3A, "beq": 0x3B, "bge": 0x3C, "bgt": 0x3D,
          "ble": 0x3E, "blt": 0x3F, "bne": 0x40}
    SIMPLE = {"nop": 0x00, "ldnull": 0x14, "dup": 0x25, "pop": 0x26, "ret": 0x2A, "add": 0x58,
              "sub": 0x59, "ldlen": 0x8E, "conv.i4": 0x69, "conv.u2": 0xD1, "conv.u1": 0xD2,
              "ldelem.u1": 0x91, "ldelem.ref": 0x9A, "stelem.i1": 0x9C, "stelem.ref": 0xA2,
              "ldind.r4": 0x4E, "throw": 0x7A, "ldelem.i4": 0x94, "mul": 0x5A, "shl": 0x62, "or": 0x60, "and": 0x5F, "stelem.i4": 0x9E}
    TOK = {"call": 0x28, "callvirt": 0x6F, "newobj": 0x73, "ldstr": 0x72, "ldfld": 0x7B,
           "ldflda": 0x7C, "stfld": 0x7D, "ldsfld": 0x7E, "ldsflda": 0x7F, "stsfld": 0x80,
           "ldtoken": 0xD0, "newarr": 0x8D, "box": 0x8C, "castclass": 0x74, "unbox.any": 0xA5, "ldelema": 0x8F, "isinst": 0x75}

    def __init__(self):
        self.code = bytearray()
        self.labels = {}
        self.fix = []

    def label(self, name):
        assert name not in self.labels, name
        self.labels[name] = len(self.code)

    def e(self, name, arg=None):
        c = self.code
        if name in self.SIMPLE:
            c.append(self.SIMPLE[name])
        elif name in self.TOK:
            c.append(self.TOK[name])
            c += struct.pack("<I", arg)
        elif name in self.BR:
            c.append(self.BR[name])
            self.fix.append((len(c), arg))
            c += b"\0\0\0\0"
        elif name == "ldc.i4":
            c.append(0x20)
            c += struct.pack("<i", arg)
        elif name == "ldarg":
            c += bytes([0x0E, arg])
        elif name == "ldloc":
            c += bytes([0x11, arg])
        elif name == "ldloca":
            c += bytes([0x12, arg])
        elif name == "stloc":
            c += bytes([0x13, arg])
        elif name == "switch":
            c.append(0x45)
            c += struct.pack("<I", len(arg))
            base = len(c) + 4 * len(arg)
            for lab in arg:
                self.fix.append((len(c), lab, base))
                c += b"\0\0\0\0"
        else:
            raise KeyError(name)
        return self

    def finish(self):
        for f in self.fix:
            pos, lab = f[0], f[1]
            base = f[2] if len(f) == 3 else pos + 4
            struct.pack_into("<i", self.code, pos, self.labels[lab] - base)
        return bytes(self.code)


class Asm:
    def __init__(self, name):
        self.name = name
        self.strings = bytearray(b"\0")
        self.blob = bytearray(b"\0")
        self.us = bytearray(b"\0")
        self._s, self._b = {}, {}
        self.asmrefs, self.typerefs, self.typespecs, self.memberrefs = [], [], [], []
        self.sigs, self.methods = [], []
        self._tr, self._mr, self._ts = {}, {}, {}

    # heaps
    def S(self, s):
        if s == "":
            return 0
        if s not in self._s:
            self._s[s] = len(self.strings)
            self.strings += s.encode("utf-8") + b"\0"
        return self._s[s]

    def B(self, b):
        b = bytes(b)
        if not b:
            return 0
        if b not in self._b:
            self._b[b] = len(self.blob)
            self.blob += cuint(len(b)) + b
        return self._b[b]

    def ldstr(self, s):
        off = len(self.us)
        raw = s.encode("utf-16le")
        self.us += cuint(len(raw) + 1) + raw + b"\0"
        return 0x70000000 | off

    # references
    def asmref(self, name, version=(0, 0, 0, 0), token=b""):
        self.asmrefs.append((version, token, name))
        return len(self.asmrefs)

    def typeref(self, asmref, ns, name):
        k = (asmref, ns, name)
        if k not in self._tr:
            self.typerefs.append(k)
            self._tr[k] = len(self.typerefs)
        return self._tr[k]

    def cls(self, typeref):
        return b"\x12" + cuint((typeref << 2) | 1)

    def vt(self, typeref):
        return b"\x11" + cuint((typeref << 2) | 1)

    def tref_token(self, typeref):
        return 0x01000000 | typeref

    def typespec(self, sig):
        if sig not in self._ts:
            self.typespecs.append(sig)
            self._ts[sig] = len(self.typespecs)
        return self._ts[sig]

    def member(self, typeref, name, sig, spec=False):
        parent = (typeref << 3) | (4 if spec else 1)
        k = (parent, name, bytes(sig))
        if k not in self._mr:
            self.memberrefs.append(k)
            self._mr[k] = len(self.memberrefs)
        return 0x0A000000 | self._mr[k]

    def method(self, name, sig, il, locals_sig=None, maxstack=16):
        lt = 0
        if locals_sig:
            self.sigs.append(locals_sig)
            lt = 0x11000000 | len(self.sigs)
        self.methods.append((name, sig, il, lt, maxstack))
        return 0x06000000 | len(self.methods)

    # image
    def build(self, entry_method=1):
        text_rva, file_align = 0x2000, 0x200
        text = bytearray(b"\0" * 72)                       # CLI header placeholder
        rvas = []
        for name, sig, il, lt, maxstack in self.methods:
            while len(text) % 4:
                text.append(0)
            rvas.append(text_rva + len(text))
            text += struct.pack("<HHII", 0x3013, maxstack, len(il), lt) + il
        while len(text) % 4:
            text.append(0)
        md_off = len(text)

        obj = self.typeref(1, "System", "Object")         # asmref 1 must be mscorlib
        H = lambda *v: struct.pack("<%dH" % len(v), *v)
        tables = {}
        tables[0x00] = [H(0, self.S(self.name + ".exe"), 1, 0, 0)]
        tables[0x02] = [struct.pack("<IHHHHH", 0, self.S("<Module>"), 0, 0, 1, 1),
                        struct.pack("<IHHHHH", 0x00100001, self.S("Host"), self.S("Probe"),
                                    (obj << 2) | 1, 1, 1)]
        tables[0x06] = [struct.pack("<IHHHHH", rvas[i], 0, 0x0096, self.S(m[0]), self.B(m[1]), 1)
                        for i, m in enumerate(self.methods)]
        tables[0x11] = [H(self.B(s)) for s in self.sigs]
        tables[0x1B] = [H(self.B(s)) for s in self.typespecs]
        tables[0x0A] = [H(p, self.S(n), self.B(s)) for p, n, s in self.memberrefs]
        tables[0x01] = [H((a << 2) | 2, self.S(n), self.S(ns)) for a, ns, n in self.typerefs]
        tables[0x20] = [struct.pack("<IHHHHIHHH", 0x8004, 1, 0, 0, 0, 0, 0, self.S(self.name), 0)]
        tables[0x23] = [struct.pack("<HHHHIHHHH", v[0], v[1], v[2], v[3], 0, self.B(tok), self.S(n), 0, 0)
                        for v, tok, n in self.asmrefs]
        valid = 0
        for t in tables:
            if tables[t]:
                valid |= 1 << t
        ts = struct.pack("<IBBBBQQ", 0, 2, 0, 0, 1, valid, 0x16003301FA00)
        for t in sorted(tables):
            if tables[t]:
                ts += struct.pack("<I", len(tables[t]))
        for t in sorted(tables):
            ts += b"".join(tables[t])

        def pad4(b):
            b = bytes(b)
            return b + b"\0" * (-len(b) % 4)

        streams = [("#~", pad4(ts)), ("#Strings", pad4(self.strings)), ("#US", pad4(self.us)),
                   ("#GUID", bytes(range(1, 17))), ("#Blob", pad4(self.blob))]
        ver = b"v4.0.30319\0\0"
        hdr = b"BSJB" + struct.pack("<HHII", 1, 1, 0, len(ver)) + ver + struct.pack("<HH", 0, len(streams))
        hsize = len(hdr) + sum(8 + len(pad4(n.encode() + b"\0")) for n, _ in streams)
        off = hsize
        body = b""
        for n, data in streams:
            hdr += struct.pack("<II", off, len(data)) + pad4(n.encode() + b"\0")
            off += len(data)
            body += data
        md = hdr + body
        text += md
        struct.pack_into("<IHHIIII", text, 0, 72, 2, 5, text_rva + md_off, len(md), 1,
                         0x06000000 | entry_method)
        raw = bytes(text) + b"\0" * (-len(text) % file_align)

        dos = bytearray(0x80)
        dos[0:2] = b"MZ"
        struct.pack_into("<I", dos, 0x3C, 0x80)
        coff = struct.pack("<HHIIIHH", 0x14C, 1, 0, 0, 0, 0xE0, 0x0102)
        opt = struct.pack("<HBBIIIIII", 0x10B, 8, 0, len(raw), 0, 0, 0, text_rva, 0x4000)
        opt += struct.pack("<IIIHHHHHHIIIIHHIIIIII", 0x400000, 0x2000, file_align, 4, 0, 0, 0, 4, 0, 0,
                           text_rva + ((len(text) + 0x1FFF) & ~0x1FFF), 0x200, 0, 3, 0x8540,
                           0x100000, 0x1000, 0x100000, 0x1000, 0, 16)
        dirs = bytearray(16 * 8)
        struct.pack_into("<II", dirs, 14 * 8, text_rva, 72)
        opt += bytes(dirs)
        assert len(opt) == 0xE0, len(opt)
        sec = b".text\0\0\0" + struct.pack("<IIIIIIHHI", len(text), text_rva, len(raw), 0x200, 0, 0, 0, 0,
                                           0x60000020)
        head = bytes(dos) + b"PE\0\0" + coff + opt + sec
        head += b"\0" * (0x200 - len(head))
        return head + raw
