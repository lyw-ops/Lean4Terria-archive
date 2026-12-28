#!/usr/bin/env python3
"""Minimal read-only ECMA-335 metadata + IL reader (stdlib only).

Used as an oracle against the locally installed vanilla Terraria assembly:
  * list the IL of a method (e.g. Terraria.IO.WorldFile::SaveWorldHeader) so the
    exact write order of the .wld header can be read off the shipped binary;
  * recover constant `bool[]` table writes such as `Main.tileSolid[N] = true`.

It never writes next to the assembly; output goes to stdout / the path you pass.

usage:
  cil_probe.py <assembly> find <substring>                 # list Type::Method names
  cil_probe.py <assembly> il <Type> <Method>               # disassemble
  cil_probe.py <assembly> writes <Type> <Method>           # BinaryWriter.Write order
  cil_probe.py <assembly> boolsets <json-out> F1 [F2 ...]  # Main.<F>[const]=const
"""
import bisect
import json
import struct
import sys

T_MODULE, T_TYPEREF, T_TYPEDEF, T_FIELDPTR, T_FIELD, T_METHODPTR, T_METHOD, \
    T_PARAMPTR, T_PARAM, T_IFACEIMPL, T_MEMBERREF = range(11)
T_MODULEREF, T_TYPESPEC, T_ASSEMBLYREF, T_METHODSPEC = 0x1A, 0x1B, 0x23, 0x2B


class Assembly:
    def __init__(self, path):
        self.d = d = open(path, "rb").read()
        pe = struct.unpack_from("<I", d, 0x3C)[0]
        assert d[pe:pe + 4] == b"PE\0\0", "not a PE file"
        nsec = struct.unpack_from("<H", d, pe + 6)[0]
        optsz = struct.unpack_from("<H", d, pe + 20)[0]
        opt = pe + 24
        magic = struct.unpack_from("<H", d, opt)[0]
        ddir = opt + (96 if magic == 0x10B else 112)
        cli_rva = struct.unpack_from("<I", d, ddir + 14 * 8)[0]
        self.secs = []
        so = opt + optsz
        for i in range(nsec):
            vsz, va, rsz, raw = struct.unpack_from("<IIII", d, so + 40 * i + 8)
            self.secs.append((va, max(vsz, rsz), raw))
        cli = self.off(cli_rva)
        md_rva = struct.unpack_from("<I", d, cli + 8)[0]
        md = self.off(md_rva)
        assert d[md:md + 4] == b"BSJB"
        vlen = struct.unpack_from("<I", d, md + 12)[0]
        p = md + 16 + vlen + 2
        nstreams = struct.unpack_from("<H", d, p)[0]
        p += 2
        self.streams = {}
        for _ in range(nstreams):
            o, s = struct.unpack_from("<II", d, p)
            p += 8
            e = d.index(b"\0", p)
            name = d[p:e].decode()
            p = (e + 4) & ~3
            self.streams[name] = (md + o, s)
        self.strings = self.streams["#Strings"][0]
        self.blob = self.streams["#Blob"][0]
        self.us = self.streams.get("#US", (0, 0))[0]
        self._tables()

    def off(self, rva):
        for va, sz, raw in self.secs:
            if va <= rva < va + sz:
                return rva - va + raw
        raise ValueError("rva %x" % rva)

    def _tables(self):
        d = self.d
        t = (self.streams.get("#~") or self.streams["#-"])[0]
        heap = d[t + 6]
        valid = struct.unpack_from("<Q", d, t + 8)[0]
        p = t + 24
        self.rows = [0] * 64
        for i in range(64):
            if valid >> i & 1:
                self.rows[i] = struct.unpack_from("<I", d, p)[0]
                p += 4
        S = 4 if heap & 1 else 2
        G = 4 if heap & 2 else 2
        B = 4 if heap & 4 else 2
        self.S, self.B = S, B

        def idx(tb):
            return 4 if self.rows[tb] > 0xFFFF else 2

        def coded(tbs, bits):
            return 4 if max(self.rows[x] for x in tbs) >= (1 << (16 - bits)) else 2

        tdor = coded([T_TYPEDEF, T_TYPEREF, T_TYPESPEC], 2)
        rscope = coded([T_MODULE, T_MODULEREF, T_ASSEMBLYREF, T_TYPEREF], 2)
        mrp = coded([T_TYPEDEF, T_TYPEREF, T_MODULEREF, T_METHOD, T_TYPESPEC], 3)
        self.schema = {
            T_MODULE: [2, S, G, G, G],
            T_TYPEREF: [rscope, S, S],
            T_TYPEDEF: [4, S, S, tdor, idx(T_FIELD), idx(T_METHOD)],
            T_FIELDPTR: [idx(T_FIELD)],
            T_FIELD: [2, S, B],
            T_METHODPTR: [idx(T_METHOD)],
            T_METHOD: [4, 2, 2, S, B, idx(T_PARAM)],
            T_PARAMPTR: [idx(T_PARAM)],
            T_PARAM: [2, 2, S],
            T_IFACEIMPL: [idx(T_TYPEDEF), tdor],
            T_MEMBERREF: [mrp, S, B],
        }
        self.tbl_off = {}
        for tb in range(11):
            self.tbl_off[tb] = p
            p += sum(self.schema[tb]) * self.rows[tb]
        assert self.rows[T_FIELDPTR] == 0 and self.rows[T_METHODPTR] == 0, \
            "unoptimised metadata (#-) not supported"
        self.typedefs = [self.row(T_TYPEDEF, i + 1) for i in range(self.rows[T_TYPEDEF])]
        self.field_starts = [r[4] for r in self.typedefs]
        self.method_starts = [r[5] for r in self.typedefs]

    def row(self, tb, rid):
        sch = self.schema[tb]
        p = self.tbl_off[tb] + (rid - 1) * sum(sch)
        out = []
        for w in sch:
            out.append(struct.unpack_from("<I" if w == 4 else "<H", self.d, p)[0])
            p += w
        return out

    def s(self, o):
        p = self.strings + o
        return self.d[p:self.d.index(b"\0", p)].decode("utf-8", "replace")

    def blob_at(self, o):
        p = self.blob + o
        n, p = self._clen(p)
        return self.d[p:p + n]

    def _clen(self, p):
        b = self.d[p]
        if b & 0x80 == 0:
            return b, p + 1
        if b & 0xC0 == 0x80:
            return ((b & 0x3F) << 8) | self.d[p + 1], p + 2
        return ((b & 0x1F) << 24) | (self.d[p + 1] << 16) | (self.d[p + 2] << 8) | self.d[p + 3], p + 4

    def userstring(self, o):
        p = self.us + o
        n, p = self._clen(p)
        return self.d[p:p + n - 1].decode("utf-16le", "replace")

    def typedef_name(self, rid):
        r = self.typedefs[rid - 1]
        ns = self.s(r[2])
        return (ns + "." if ns else "") + self.s(r[1])

    def typeref_name(self, rid):
        r = self.row(T_TYPEREF, rid)
        ns = self.s(r[2])
        return (ns + "." if ns else "") + self.s(r[1])

    def field_name(self, rid):
        owner = bisect.bisect_right(self.field_starts, rid)
        return self.typedef_name(owner) + "::" + self.s(self.row(T_FIELD, rid)[1])

    def method_name(self, rid):
        owner = bisect.bisect_right(self.method_starts, rid)
        return self.typedef_name(owner) + "::" + self.s(self.row(T_METHOD, rid)[3])

    ELEM = {1: "void", 2: "bool", 3: "char", 4: "sbyte", 5: "byte", 6: "short", 7: "ushort",
            8: "int", 9: "uint", 0xA: "long", 0xB: "ulong", 0xC: "float", 0xD: "double",
            0xE: "string", 0x1C: "object", 0x18: "IntPtr", 0x19: "UIntPtr"}

    def sig_params(self, blob):
        """Best-effort decode of a method signature's parameter list."""
        try:
            p = 1
            if blob[0] & 0x10:
                p += 1
            n = blob[p]
            p += 1
            out = []
            for i in range(n + 1):
                t, p = self._sigtype(blob, p)
                out.append(t)
            return "(" + ",".join(out[1:]) + ")"
        except Exception:
            return "(?)"

    def _sigtype(self, b, p):
        e = b[p]
        p += 1
        if e in self.ELEM:
            return self.ELEM[e], p
        if e in (0x11, 0x12):
            v = b[p]
            if v & 0x80:
                v = ((v & 0x3F) << 8) | b[p + 1]
                p += 1
            p += 1
            tag, rid = v & 3, v >> 2
            nm = self.typedef_name(rid) if tag == 0 else self.typeref_name(rid) if tag == 1 else "typespec"
            return nm.split(".")[-1], p
        if e == 0x1D:
            t, p = self._sigtype(b, p)
            return t + "[]", p
        if e == 0x10:
            t, p = self._sigtype(b, p)
            return "ref " + t, p
        raise ValueError(e)

    def token(self, tok):
        tb, rid = tok >> 24, tok & 0xFFFFFF
        try:
            if tb == 0x04:
                return self.field_name(rid)
            if tb == 0x06:
                r = self.row(T_METHOD, rid)
                return self.method_name(rid) + self.sig_params(self.blob_at(r[4]))
            if tb == 0x0A:
                r = self.row(T_MEMBERREF, rid)
                tag, prid = r[0] & 7, r[0] >> 3
                owner = (self.typedef_name(prid) if tag == 0 else
                         self.typeref_name(prid) if tag == 1 else
                         self.method_name(prid) if tag == 3 else "typespec")
                blob = self.blob_at(r[2])
                suffix = "" if blob[:1] == b"\x06" else self.sig_params(blob)
                return owner + "::" + self.s(r[1]) + suffix
            if tb == 0x02:
                return self.typedef_name(rid)
            if tb == 0x01:
                return self.typeref_name(rid)
            if tb == 0x70:
                return repr(self.userstring(rid))
        except Exception as ex:  # keep disassembly going
            return "tok:%08x(%s)" % (tok, ex)
        return "tok:%08x" % tok

    def methods(self):
        for ti, r in enumerate(self.typedefs):
            lo = r[5]
            hi = self.typedefs[ti + 1][5] if ti + 1 < len(self.typedefs) else self.rows[T_METHOD] + 1
            tn = self.typedef_name(ti + 1)
            for rid in range(lo, hi):
                m = self.row(T_METHOD, rid)
                yield tn, self.s(m[3]), rid, m[0]

    def body(self, rva):
        p = self.off(rva)
        b = self.d[p]
        if b & 3 == 2:
            return self.d[p + 1:p + 1 + (b >> 2)]
        size = struct.unpack_from("<I", self.d, p + 4)[0]
        return self.d[p + 12:p + 12 + size]


# ---- IL decoding -----------------------------------------------------------
N1 = {0x00: "nop", 0x02: "ldarg.0", 0x03: "ldarg.1", 0x04: "ldarg.2", 0x05: "ldarg.3",
      0x06: "ldloc.0", 0x07: "ldloc.1", 0x08: "ldloc.2", 0x09: "ldloc.3",
      0x0A: "stloc.0", 0x0B: "stloc.1", 0x0C: "stloc.2", 0x0D: "stloc.3",
      0x14: "ldnull", 0x25: "dup", 0x26: "pop", 0x2A: "ret", 0x58: "add", 0x59: "sub",
      0x5A: "mul", 0x5B: "div", 0x90: "ldelem.i1", 0x91: "ldelem.u1", 0x94: "ldelem.i4",
      0x9A: "ldelem.ref", 0x9C: "stelem.i1", 0x9E: "stelem.i4", 0xA2: "stelem.ref",
      0x8E: "ldlen", 0x69: "conv.i4", 0x6C: "conv.r8", 0xD2: "conv.u1", 0x68: "conv.i2",
      0x6B: "conv.r4", 0x6A: "conv.i8", 0xFE01: "ceq", 0xFE02: "cgt", 0xFE04: "clt"}
OPER1 = {}
for o, n in [(0x0E, "ldarg.s"), (0x0F, "ldarga.s"), (0x10, "starg.s"), (0x11, "ldloc.s"),
             (0x12, "ldloca.s"), (0x13, "stloc.s"), (0x1F, "ldc.i4")]:
    OPER1[o] = (n, 1, "i")
for o, n in zip(range(0x2B, 0x38), ["br.s", "brfalse.s", "brtrue.s", "beq.s", "bge.s", "bgt.s",
                                    "ble.s", "blt.s", "bne.un.s", "bge.un.s", "bgt.un.s",
                                    "ble.un.s", "blt.un.s"]):
    OPER1[o] = (n, 1, "br")
OPER1[0xDE] = ("leave.s", 1, "br")
for o, n in zip(range(0x38, 0x45), ["br", "brfalse", "brtrue", "beq", "bge", "bgt", "ble", "blt",
                                    "bne.un", "bge.un", "bgt.un", "ble.un", "blt.un"]):
    OPER1[o] = (n, 4, "br")
OPER1[0xDD] = ("leave", 4, "br")
OPER1[0x20] = ("ldc.i4", 4, "i")
OPER1[0x21] = ("ldc.i8", 8, "i")
OPER1[0x22] = ("ldc.r4", 4, "r")
OPER1[0x23] = ("ldc.r8", 8, "r")
for o, n in [(0x27, "jmp"), (0x28, "call"), (0x29, "calli"), (0x6F, "callvirt"), (0x73, "newobj"),
             (0x70, "cpobj"), (0x71, "ldobj"), (0x72, "ldstr"), (0x74, "castclass"),
             (0x75, "isinst"), (0x79, "unbox"), (0x7B, "ldfld"), (0x7C, "ldflda"),
             (0x7D, "stfld"), (0x7E, "ldsfld"), (0x7F, "ldsflda"), (0x80, "stsfld"),
             (0x81, "stobj"), (0x8C, "box"), (0x8D, "newarr"), (0x8F, "ldelema"),
             (0xA3, "ldelem"), (0xA4, "stelem"), (0xA5, "unbox.any"), (0xC2, "refanyval"),
             (0xC6, "mkrefany"), (0xD0, "ldtoken")]:
    OPER1[o] = (n, 4, "tok")
OPER2 = {0x06: ("ldftn", 4, "tok"), 0x07: ("ldvirtftn", 4, "tok"), 0x15: ("initobj", 4, "tok"),
         0x16: ("constrained.", 4, "tok"), 0x1C: ("sizeof", 4, "tok"),
         0x09: ("ldarg", 2, "i"), 0x0A: ("ldarga", 2, "i"), 0x0B: ("starg", 2, "i"),
         0x0C: ("ldloc", 2, "i"), 0x0D: ("ldloca", 2, "i"), 0x0E: ("stloc", 2, "i"),
         0x12: ("unaligned.", 1, "i"), 0x19: ("no.", 1, "i")}


def decode(code):
    """Yield (offset, name, operand) where operand is int/float/token/None."""
    p = 0
    n = len(code)
    while p < n:
        o = p
        op = code[p]
        p += 1
        if op == 0xFE:
            op2 = code[p]
            p += 1
            if op2 in OPER2:
                name, sz, kind = OPER2[op2]
            else:
                yield o, N1.get(0xFE00 | op2, "fe%02x" % op2), None, None
                continue
        elif 0x15 <= op <= 0x1E:
            yield o, "ldc.i4", op - 0x16, "i"
            continue
        elif op == 0x45:
            cnt = struct.unpack_from("<I", code, p)[0]
            base = p + 4 + 4 * cnt
            tg = [base + struct.unpack_from("<i", code, p + 4 + 4 * k)[0] for k in range(cnt)]
            p = base
            yield o, "switch", "(" + ", ".join("IL_%04x" % t for t in tg) + ")", "sw"
            continue
            continue
        elif op in OPER1:
            name, sz, kind = OPER1[op]
        else:
            yield o, N1.get(op, "op%02x" % op), None, None
            continue
        raw = code[p:p + sz]
        p += sz
        if kind == "r":
            v = struct.unpack("<f" if sz == 4 else "<d", raw)[0]
        elif kind == "tok":
            v = struct.unpack("<I", raw)[0]
        else:
            v = int.from_bytes(raw, "little", signed=True)
            if kind == "br":
                v = p + v
        yield o, name, v, kind


def find_method(asm, tname, mname):
    hits = [(t, m, rid, rva) for t, m, rid, rva in asm.methods()
            if (t == tname or t.endswith("." + tname)) and m == mname and rva]
    if not hits:
        sys.exit("method not found: %s::%s" % (tname, mname))
    return hits


def cmd_il(asm, tname, mname):
    for t, m, rid, rva in find_method(asm, tname, mname):
        print("== %s::%s (MethodDef %d, RVA 0x%x)" % (t, m, rid, rva))
        for o, name, v, kind in decode(asm.body(rva)):
            if kind == "tok":
                print("  IL_%04x %-10s %s" % (o, name, asm.token(v)))
            elif kind == "br":
                print("  IL_%04x %-10s IL_%04x" % (o, name, v))
            elif v is None:
                print("  IL_%04x %s" % (o, name))
            else:
                print("  IL_%04x %-10s %r" % (o, name, v))


def cmd_writes(asm, tname, mname):
    """Condensed view: every BinaryWriter.Write call with what was pushed before it."""
    for t, m, rid, rva in find_method(asm, tname, mname):
        print("== %s::%s" % (t, m))
        pend = []
        for o, name, v, kind in decode(asm.body(rva)):
            if kind == "tok":
                txt = asm.token(v)
                if name in ("call", "callvirt") and "BinaryWriter::Write" in txt:
                    print("  IL_%04x Write%-9s <- %s" % (o, txt.split("Write")[-1], " ; ".join(pend[-6:])))
                    pend = []
                    continue
                pend.append(("%s " % name if name not in ("ldsfld", "ldfld") else "") + txt)
            elif kind == "br":
                print("  IL_%04x   [%s -> IL_%04x]%s" % (o, name, v, ("  pending: " + " ; ".join(pend)) if pend else ""))
                pend = []
            elif kind in ("i", "r"):
                pend.append("%s %r" % (name, v))
            elif name not in ("ldarg.0", "ldarg.1", "nop", "ldloc.0", "ldloc.1", "ldloc.2", "ldloc.3"):
                pend.append(name)
            else:
                pend.append(name)


def cmd_boolsets(asm, out, fields):
    """Collect `ldsfld <F>; ldc.i4 K; ldc.i4 V; stelem.i1` over every method."""
    want = set(fields)
    res = {f: {} for f in fields}
    prov = {f: {} for f in fields}
    other = {f: [] for f in fields}  # non-constant accesses (loops etc.), for the caveat list
    for t, m, rid, rva in asm.methods():
        if not rva:
            continue
        try:
            ins = list(decode(asm.body(rva)))
        except Exception:
            continue
        for i, (o, name, v, kind) in enumerate(ins):
            if name != "ldsfld" or kind != "tok" or v >> 24 != 4:
                continue
            fn = asm.field_name(v & 0xFFFFFF)
            if fn not in want:
                continue
            nx = ins[i + 1:i + 4]
            if (len(nx) == 3 and nx[0][1] == "ldc.i4" and nx[1][1] == "ldc.i4" and nx[2][1] == "stelem.i1"):
                k, val = nx[0][2], bool(nx[1][2])
                where = "%s::%s" % (t, m)
                res[fn].setdefault(k, []).append(val)
                prov[fn].setdefault(k, []).append(where)
            else:
                # is this a store through a non-constant index?  look ahead for stelem.i1 before next ldsfld of same
                for j in range(i + 1, min(i + 8, len(ins))):
                    if ins[j][1] == "stelem.i1":
                        other[fn].append("%s::%s@IL_%04x" % (t, m, o))
                        break
                    if ins[j][1] in ("ldelem.u1", "ldelem.i1", "ldlen", "ldsfld", "call", "callvirt", "stsfld"):
                        break
    doc = {"assembly": sys.argv[1], "fields": {}}
    for f in fields:
        doc["fields"][f] = {
            "const_writes": {str(k): {"values_in_il_order": v, "methods": sorted(set(prov[f][k]))}
                             for k, v in sorted(res[f].items())},
            "non_constant_index_stores": sorted(set(other[f])),
        }
        print("%s: %d constant indices, %d non-constant store sites" %
              (f, len(res[f]), len(set(other[f]))))
    json.dump(doc, open(out, "w"), indent=1)


def main():
    asm = Assembly(sys.argv[1])
    cmd = sys.argv[2]
    if cmd == "find":
        for t, m, rid, rva in asm.methods():
            if sys.argv[3].lower() in (t + "::" + m).lower():
                print("%s::%s rva=0x%x" % (t, m, rva))
    elif cmd == "il":
        cmd_il(asm, sys.argv[3], sys.argv[4])
    elif cmd == "writes":
        cmd_writes(asm, sys.argv[3], sys.argv[4])
    elif cmd == "boolsets":
        cmd_boolsets(asm, sys.argv[3], sys.argv[4:])
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
