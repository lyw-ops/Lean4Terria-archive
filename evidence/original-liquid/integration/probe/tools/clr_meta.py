#!/usr/bin/env python3
"""Full ECMA-335 table reader on top of cil_probe.Assembly (read-only, stdlib).

usage:
  clr_meta.py <assembly> info                      assembly name, refs, entry point, resources
  clr_meta.py <assembly> type <Full.Type.Name>     fields + methods with flags, signatures, param names
"""
import os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cil_probe import Assembly

S, G, B = "S", "G", "B"
CODED = {
    "TypeDefOrRef": (2, [0x02, 0x01, 0x1B]),
    "HasConstant": (2, [0x04, 0x08, 0x17]),
    "HasCustomAttribute": (5, [0x06, 0x04, 0x01, 0x02, 0x08, 0x09, 0x0A, 0x00, 0x0E, 0x17, 0x14, 0x11,
                               0x1A, 0x1B, 0x20, 0x23, 0x26, 0x27, 0x28, 0x2A, 0x2C, 0x2B]),
    "HasFieldMarshal": (1, [0x04, 0x08]),
    "HasDeclSecurity": (2, [0x02, 0x06, 0x20]),
    "MemberRefParent": (3, [0x02, 0x01, 0x1A, 0x06, 0x1B]),
    "HasSemantics": (1, [0x14, 0x17]),
    "MethodDefOrRef": (1, [0x06, 0x0A]),
    "MemberForwarded": (1, [0x04, 0x06]),
    "Implementation": (2, [0x26, 0x23, 0x27]),
    "CustomAttributeType": (3, [0x06, 0x0A]),
    "ResolutionScope": (2, [0x00, 0x1A, 0x23, 0x01]),
    "TypeOrMethodDef": (1, [0x02, 0x06]),
}
T = lambda n: ("T", n)
SCHEMA = {
    0x00: [2, S, G, G, G], 0x01: ["ResolutionScope", S, S],
    0x02: [4, S, S, "TypeDefOrRef", T(0x04), T(0x06)], 0x03: [T(0x04)], 0x04: [2, S, B],
    0x05: [T(0x06)], 0x06: [4, 2, 2, S, B, T(0x08)], 0x07: [T(0x08)], 0x08: [2, 2, S],
    0x09: [T(0x02), "TypeDefOrRef"], 0x0A: ["MemberRefParent", S, B], 0x0B: [2, "HasConstant", B],
    0x0C: ["HasCustomAttribute", "CustomAttributeType", B], 0x0D: ["HasFieldMarshal", B],
    0x0E: [2, "HasDeclSecurity", B], 0x0F: [2, 4, T(0x02)], 0x10: [4, T(0x04)], 0x11: [B],
    0x12: [T(0x02), T(0x14)], 0x13: [T(0x14)], 0x14: [2, S, "TypeDefOrRef"],
    0x15: [T(0x02), T(0x17)], 0x16: [T(0x17)], 0x17: [2, S, B], 0x18: [2, T(0x06), "HasSemantics"],
    0x19: [T(0x02), "MethodDefOrRef", "MethodDefOrRef"], 0x1A: [S], 0x1B: [B],
    0x1C: [2, "MemberForwarded", S, T(0x1A)], 0x1D: [4, T(0x04)], 0x1E: [4, 4], 0x1F: [4],
    0x20: [4, 2, 2, 2, 2, 4, B, S, S], 0x21: [4], 0x22: [4, 4, 4],
    0x23: [2, 2, 2, 2, 4, B, S, S, B], 0x24: [4, T(0x23)], 0x25: [4, 4, 4, T(0x23)],
    0x26: [4, S, B], 0x27: [4, 4, S, S, "Implementation"], 0x28: [4, 4, S, "Implementation"],
    0x29: [T(0x02), T(0x02)], 0x2A: [2, 2, "TypeOrMethodDef", S], 0x2B: ["MethodDefOrRef", B],
    0x2C: [T(0x2A), "TypeDefOrRef"],
}


class Meta(Assembly):
    def _tables(self):
        super()._tables()
        d = self.d
        t = (self.streams.get("#~") or self.streams["#-"])[0]
        heap = d[t + 6]
        valid = struct.unpack_from("<Q", d, t + 8)[0]
        p = t + 24 + 4 * bin(valid).count("1")
        w = {S: 4 if heap & 1 else 2, G: 4 if heap & 2 else 2, B: 4 if heap & 4 else 2}

        def width(c):
            if isinstance(c, int):
                return c
            if c in w:
                return w[c]
            if isinstance(c, tuple):
                return 4 if self.rows[c[1]] > 0xFFFF else 2
            bits, tbs = CODED[c]
            return 4 if max(self.rows[x] for x in tbs) >= (1 << (16 - bits)) else 2

        self.fschema, self.foff = {}, {}
        for tb in range(0x2D):
            self.fschema[tb] = [width(c) for c in SCHEMA[tb]]
            self.foff[tb] = p
            p += sum(self.fschema[tb]) * self.rows[tb]
        cli = self.off(struct.unpack_from("<I", d, self._ddir() + 14 * 8)[0])
        self.entry_token = struct.unpack_from("<I", d, cli + 20)[0]
        self.res_rva = struct.unpack_from("<I", d, cli + 24)[0]

    def _ddir(self):
        d = self.d
        pe = struct.unpack_from("<I", d, 0x3C)[0]
        opt = pe + 24
        return opt + (96 if struct.unpack_from("<H", d, opt)[0] == 0x10B else 112)

    def frow(self, tb, rid):
        sch = self.fschema[tb]
        p = self.foff[tb] + (rid - 1) * sum(sch)
        out = []
        for wd in sch:
            out.append(struct.unpack_from("<I" if wd == 4 else "<H", self.d, p)[0])
            p += wd
        return out

    def assembly(self):
        r = self.frow(0x20, 1)
        return {"name": self.s(r[7]), "version": r[1:5]}

    def assembly_refs(self):
        out = []
        for i in range(1, self.rows[0x23] + 1):
            r = self.frow(0x23, i)
            out.append({"rid": i, "name": self.s(r[6]), "version": r[0:4], "flags": r[4],
                        "token": self.blob_at(r[5]).hex()})
        return out

    def typeref_scope(self, rid):
        r = self.frow(0x01, rid)
        tag, idx = r[0] & 3, r[0] >> 2
        if tag == 2:
            return self.s(self.frow(0x23, idx)[6])
        return ["module", "moduleref", "asmref", "nested:" + (self.typeref_name(idx) if tag == 3 else "")][tag]

    def resources(self):
        out = []
        for i in range(1, self.rows[0x28] + 1):
            r = self.frow(0x28, i)
            out.append((self.s(r[2]), r[0], r[3]))
        return out

    def resource_bytes(self, name):
        for n, offset, impl in self.resources():
            if n == name and impl == 0:
                p = self.off(self.res_rva) + offset
                ln = struct.unpack_from("<I", self.d, p)[0]
                return self.d[p + 4:p + 4 + ln]
        raise KeyError(name)

    def sig_text(self, blob, kind="method"):
        try:
            if kind == "field":
                return self._sigtype(blob, 1)[0]
            p = 1
            n = blob[p]; p += 1
            ret, p = self._sigtype(blob, p)
            ps = []
            for _ in range(n):
                t, p = self._sigtype(blob, p)
                ps.append(t)
            return ret, ps, bool(blob[0] & 0x20)
        except Exception as ex:
            return "?(%s) %s" % (ex, blob.hex())

    def describe_type(self, full):
        for ti, r in enumerate(self.typedefs):
            if self.typedef_name(ti + 1) != full:
                continue
            nxt = self.typedefs[ti + 1] if ti + 1 < len(self.typedefs) else None
            print("type %s flags=0x%x" % (full, r[0]))
            for rid in range(r[4], nxt[4] if nxt else self.rows[0x04] + 1):
                f = self.frow(0x04, rid)
                blob = self.blob_at(f[2])
                print("  field %-28s %-7s %-10s sig=%s (%s)" % (
                    self.s(f[1]), "static" if f[0] & 0x10 else "inst",
                    ["?", "private", "famANDassem", "assembly", "family", "famORassem", "public"][f[0] & 7],
                    blob.hex(), self.sig_text(blob, "field")))
            for rid in range(r[5], nxt[5] if nxt else self.rows[0x06] + 1):
                m = self.frow(0x06, rid)
                blob = self.blob_at(m[4])
                nxtp = self.frow(0x06, rid + 1)[5] if rid < self.rows[0x06] else self.rows[0x08] + 1
                names = []
                for prid in range(m[5], nxtp):
                    pr = self.frow(0x08, prid)
                    if pr[1] > 0:
                        names.append(self.s(pr[2]))
                sig = self.sig_text(blob)
                acc = ["?", "private", "famANDassem", "assembly", "family", "famORassem", "public"][m[2] & 7]
                if isinstance(sig, tuple):
                    ret, ps, hasthis = sig
                    args = ", ".join("%s %s" % (t, n) for t, n in zip(ps, names + ["?"] * len(ps)))
                    print("  method %s %s %s %s(%s)  [MethodDef %d rva=0x%x sig=%s]" % (
                        acc, "static" if m[2] & 0x10 else "inst", ret, self.s(m[3]), args, rid, m[0], blob.hex()))
                else:
                    print("  method %s %s %s" % (acc, self.s(m[3]), sig))
            return
        sys.exit("type not found: " + full)


def main():
    m = Meta(sys.argv[1])
    cmd = sys.argv[2]
    if cmd == "info":
        print("assembly", m.assembly())
        for r in m.assembly_refs():
            print("  ref", r)
        tok = m.entry_token
        print("entry point token 0x%08x = %s" % (tok, m.method_name(tok & 0xFFFFFF)))
        res = m.resources()
        print("%d manifest resources" % len(res))
        for n, o, impl in res:
            if n.lower().endswith((".dll", ".exe")):
                print("  embedded", n)
    elif cmd == "type":
        for t in sys.argv[3:]:
            m.describe_type(t)


if __name__ == "__main__":
    main()
