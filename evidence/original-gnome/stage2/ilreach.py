"""Constant-propagate NPC.type through a dumped IL method and list the reachable instructions.
usage: ilreach.py IL.txt TYPE [TYPE2]   -> prints reachable ranges for TYPE, and the diff against TYPE2.
Values: only `this`, NPC.type/netID (= TYPE) and integer constants are known; every other value is unknown.
Locals keep known values path-sensitively. Calls/newobj clear the stack (unknown depth below)."""
import re, sys

UNK = None
THIS = "this"

def parse(path):
    ins = []
    for line in open(path):
        m = re.match(r"IL_([0-9a-f]{4,}): (\S+)\s*(.*)$", line.rstrip("\n"))
        if m:
            ins.append((int(m.group(1), 16), m.group(2), m.group(3)))
    return ins

def run(path, typ):
    ins = parse(path)
    idx = {off: i for i, (off, _, _) in enumerate(ins)}
    def tgt(s):
        return idx[int(s.split("IL_")[1][:4] if False else s.strip().split("IL_")[1], 16)]
    reach = set()
    seen = set()
    branches = {}  # offset -> set of outcomes seen ('T','F','K')
    work = [(0, (), ())]
    while work:
        i, stack, locs = work.pop()
        key = (i, stack, locs)
        if key in seen:
            continue
        seen.add(key)
        st = list(stack); lc = dict(locs)
        while True:
            off, op, arg = ins[i]
            reach.add(off)
            def pop():
                return st.pop() if st else UNK
            def push(v):
                st.append(v)
            def nxt(j, s=None, l=None):
                work.append((j, tuple(st if s is None else s), tuple(sorted((lc if l is None else l).items()))))
            o = op
            if o == "ldarg.0":
                push(THIS)
            elif o.startswith("ldarg"):
                push(UNK)
            elif o == "ldfld":
                obj = pop()
                if obj == THIS and (arg.endswith("NPC::type") or arg.endswith("NPC::netID")):
                    push(typ)
                else:
                    push(UNK)
            elif o.startswith("ldc.i4"):
                if o == "ldc.i4.m1" or o == "ldc.i4.M1":
                    push(-1)
                elif o in ("ldc.i4", "ldc.i4.s"):
                    a = arg.strip()
                    push(int(a, 16) if a.startswith("0x") else int(a))
                else:
                    push(int(o.split(".")[-1]))
            elif o.startswith("ldc.r") or o in ("ldnull", "ldstr", "ldtoken", "ldftn", "ldsfld", "ldsflda", "sizeof") or o.startswith("ldloca"):
                push(UNK)
            elif o.startswith("ldloc"):
                n = arg.strip() if arg.strip() else "V_" + o.split(".")[-1]
                push(lc.get(n, UNK))
            elif o.startswith("stloc"):
                n = arg.strip() if arg.strip() else "V_" + o.split(".")[-1]
                v = pop()
                if v is UNK or v == THIS:
                    lc.pop(n, None)
                else:
                    lc[n] = v
            elif o == "dup":
                v = pop(); push(v); push(v)
            elif o == "pop":
                pop()
            elif o in ("add", "sub", "mul", "div", "rem", "and", "or", "xor", "shl", "shr", "ceq", "cgt", "clt", "cgt.un", "clt.un",
                       "add.ovf", "sub.ovf", "mul.ovf", "div.un", "rem.un", "shr.un"):
                b = pop(); a = pop()
                if isinstance(a, int) and isinstance(b, int) and not isinstance(a, bool):
                    r = {"add": lambda: a + b, "sub": lambda: a - b, "mul": lambda: a * b, "and": lambda: a & b, "or": lambda: a | b,
                         "xor": lambda: a ^ b, "ceq": lambda: int(a == b), "cgt": lambda: int(a > b), "clt": lambda: int(a < b),
                         "cgt.un": lambda: int((a & 0xffffffff) > (b & 0xffffffff)), "clt.un": lambda: int((a & 0xffffffff) < (b & 0xffffffff))}.get(o)
                    push(r() if r else UNK)
                elif o == "and" and (a == 0 or b == 0) and THIS not in (a, b):
                    push(0)
                else:
                    push(UNK)
            elif o in ("neg", "not") or o.startswith("conv") or o in ("box", "unbox", "unbox.any", "castclass", "isinst", "ldlen", "newarr", "ldind.r4", "ldind.i4", "ldind.u1", "ldind.ref", "ldind.i1", "ldind.r8") or o.startswith("ldind"):
                v = pop()
                if o == "neg" and isinstance(v, int):
                    push(-v)
                elif o.startswith("conv.i") and isinstance(v, int):
                    push(v)
                else:
                    push(UNK)
            elif o in ("ldflda",):
                pop(); push(UNK)
            elif o.startswith("ldelem") or o == "ldelema":
                pop(); pop(); push(UNK)
            elif o.startswith("stelem"):
                pop(); pop(); pop()
            elif o.startswith("stind") or o == "stfld":
                pop(); pop()
            elif o == "stsfld" or o == "initobj":
                pop()
            elif o in ("call", "callvirt", "newobj"):
                st = [] ; push(UNK)
                if o != "newobj" and arg.startswith("System.Void "):
                    st = []
            elif o in ("nop", "constrained.", "volatile.", "tail.", "readonly."):
                pass
            elif o in ("ret", "throw", "endfinally", "rethrow"):
                break
            elif o in ("br", "br.s", "leave", "leave.s"):
                i = tgt(arg); continue
            elif o in ("brtrue", "brtrue.s", "brfalse", "brfalse.s", "brinst", "brnull", "brzero"):
                v = pop()
                t = tgt(arg)
                taken_if = o.startswith("brtrue")
                rec = branches.setdefault(off, set())
                if isinstance(v, int) and v != THIS:
                    take = (v != 0) == taken_if
                    rec.add("T" if take else "F")
                    if take:
                        i = t; continue
                else:
                    rec.add("?")
                    nxt(t)
            elif o.startswith(("beq", "bne", "blt", "bgt", "ble", "bge")):
                b = pop(); a = pop()
                t = tgt(arg)
                rec = branches.setdefault(off, set())
                if isinstance(a, int) and isinstance(b, int) and a != THIS and b != THIS:
                    base = o.split(".")[0]
                    if ".un" in o and base != "bne":
                        a &= 0xffffffff; b &= 0xffffffff
                    take = {"beq": a == b, "bne": a != b, "blt": a < b, "bgt": a > b, "ble": a <= b, "bge": a >= b}[base]
                    rec.add("T" if take else "F")
                    if take:
                        i = t; continue
                else:
                    rec.add("?")
                    nxt(t)
            elif o == "switch":
                v = pop()
                ts = [idx[int(x, 16)] for x in re.findall(r"IL_([0-9a-f]+)", arg)]
                rec = branches.setdefault(off, set())
                if isinstance(v, int):
                    rec.add("K")
                    if 0 <= v < len(ts):
                        i = ts[v]; continue
                else:
                    rec.add("?")
                    for t in ts:
                        nxt(t)
            else:
                raise SystemExit(f"unhandled opcode {o} at IL_{off:04x}")
            i += 1
    return ins, reach, branches

def ranges(offs, ins):
    order = [o for o, _, _ in ins]
    out = []; cur = None
    s = set(offs)
    for o in order:
        if o in s:
            if cur is None:
                cur = [o, o]
            else:
                cur[1] = o
        elif cur is not None:
            out.append(tuple(cur)); cur = None
    if cur:
        out.append(tuple(cur))
    return out

if __name__ == "__main__":
    path, a = sys.argv[1], int(sys.argv[2])
    ins, ra, ba = run(path, a)
    print(f"type {a}: {len(ra)} of {len(ins)} instructions reachable; {sum(1 for v in ba.values() if '?' in v)} open branches")
    if len(sys.argv) > 3 and sys.argv[3] != "--ranges":
        b = int(sys.argv[3])
        _, rb, _ = run(path, b)
        for name, d in ((f"only {a}", ra - rb), (f"only {b}", rb - ra)):
            print(name + ":", " ".join(f"IL_{x:04x}..IL_{y:04x}" for x, y in ranges(d, ins)))
    if "--ranges" in sys.argv:
        print("reach:", " ".join(f"IL_{x:04x}..IL_{y:04x}" for x, y in ranges(ra, ins)))
