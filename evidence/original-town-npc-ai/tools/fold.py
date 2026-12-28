"""Fold an IlFlat listing (tools/IlFlat.cs) into one statement per line by symbolic stack evaluation.
Reading aid only (never used to generate Lean). usage: fold.py il/flat-X.txt > il/fold-X.txt"""
import re, sys

class S(list):
    def pop(self, *a): return super().pop(*a) if self else "<exc?>"
alll = [l.rstrip("\n") for l in open(sys.argv[1])]
sections, cur = [], None
for l in alll:
    if l.startswith("# "): cur = [l]; sections.append(cur)
    elif cur is not None: cur.append(l)
pick = int(sys.argv[2]) if len(sys.argv) > 2 else None
if pick is None:
    for k, sec in enumerate(sections): print(f"#{k} {sec[0]} ({len(sec)} lines)", file=sys.stderr)
    pick = max(range(len(sections)), key=lambda k: len(sections[k]))
lines = sections[pick]
ins = []
header = []
for l in lines:
    if l.startswith("#"):
        header.append(l); continue
    off, op, operand, pop, push = l.split("|")
    ins.append((off, op, operand, int(pop), int(push)))
static = "static=True" in header[0]
labels = set()
for off, op, operand, _, _ in ins:
    if op.startswith(("br", "b", "leave")) and operand.startswith("IL_") and op not in ("box", "break"):
        labels.add(operand)
    if op == "switch":
        labels.update(operand.split(","))

BIN = {"add": "+", "sub": "-", "mul": "*", "div": "/", "rem": "%", "and": "&", "or": "|", "xor": "^", "shl": "<<",
       "shr": ">>", "shr.un": ">>>", "div.un": "/u", "rem.un": "%u", "add.ovf": "+", "sub.ovf": "-", "mul.ovf": "*"}
CMP = {"ceq": "==", "cgt": ">", "clt": "<", "cgt.un": ">un", "clt.un": "<un"}
BR2 = {"beq": "==", "bne.un": "!=un", "blt": "<", "ble": "<=", "bgt": ">", "bge": ">=", "blt.un": "<un", "ble.un": "<=un",
       "bgt.un": ">un", "bge.un": ">=un"}
CONV = {"conv.i4": "int", "conv.r4": "float", "conv.r8": "double", "conv.u1": "byte", "conv.i1": "sbyte", "conv.i2": "short",
        "conv.u2": "ushort", "conv.i8": "long", "conv.u8": "ulong", "conv.u4": "uint", "conv.r.un": "r.un", "conv.i": "nint",
        "conv.u": "nuint", "conv.ovf.i4": "checked int", "conv.ovf.u1": "checked byte"}
out, stack, depth_at, tmp = [], S(), {}, [0]
simple = re.compile(r"^[-\w.\"&\[\]]+$")


def spill():
    global stack
    for k, e in enumerate(stack):
        if e != f"s{k}":
            out.append(f"    s{k} = {e}")
    stack = S(f"s{k}" for k in range(len(stack)))


def emit(s): out.append("    " + s)


dead = False
for off, op, operand, npop, npush in ins:
    if off in labels:
        if stack and not dead: spill()
        d = depth_at.get(off, len(stack) if not dead else 0)
        stack = S(f"s{k}" for k in range(d))
        out.append(f"{off}:")
        dead = False
    base = op[:-2] if op.endswith(".s") and op not in ("ldc.i4.s",) else op
    if base == "nop" or base.startswith(("constrained", "volatile", "readonly", "tail")): continue
    if base.startswith("ldarg"):
        n = operand if operand else "A_" + base.split(".")[1]
        stack.append("this" if n == "A_0" and not static else n)
    elif base.startswith("ldarga"): stack.append("&" + operand)
    elif base.startswith("starg"): emit(f"{operand} = {stack.pop()}")
    elif base.startswith("ldloca"): stack.append("&" + operand)
    elif base.startswith("ldloc"): stack.append(operand if operand else "V_" + base.split(".")[1])
    elif base.startswith("stloc"): emit(f"{operand if operand else 'V_' + base.split('.')[1]} = {stack.pop()}")
    elif base.startswith("ldc.i4"):
        stack.append(operand if operand else ("-1" if base.endswith("m1") else base.split(".")[-1]))
    elif base in ("ldc.r4", "ldc.r8", "ldc.i8"): stack.append(operand)
    elif base == "ldnull": stack.append("null")
    elif base == "ldstr": stack.append(operand)
    elif base == "ldfld": o = stack.pop(); stack.append(f"{o}.{operand.split('::')[1]}")
    elif base == "ldflda": o = stack.pop(); stack.append(f"&{o}.{operand.split('::')[1]}")
    elif base == "ldsfld": stack.append(operand.replace("::", "."))
    elif base == "ldsflda": stack.append("&" + operand.replace("::", "."))
    elif base == "stfld": v = stack.pop(); o = stack.pop(); emit(f"{o}.{operand.split('::')[1]} = {v}")
    elif base == "stsfld": emit(f"{operand.replace('::', '.')} = {stack.pop()}")
    elif base.startswith("ldelema"): i = stack.pop(); a = stack.pop(); stack.append(f"&{a}[{i}]")
    elif base.startswith("ldelem"): i = stack.pop(); a = stack.pop(); stack.append(f"{a}[{i}]")
    elif base.startswith("stelem"): v = stack.pop(); i = stack.pop(); a = stack.pop(); emit(f"{a}[{i}] = {v}")
    elif base == "ldlen": stack.append(f"{stack.pop()}.Length")
    elif base in BIN: b = stack.pop(); a = stack.pop(); stack.append(f"({a} {BIN[base]} {b})")
    elif base in CMP: b = stack.pop(); a = stack.pop(); stack.append(f"({a} {CMP[base]} {b})")
    elif base == "neg": stack.append(f"-{stack.pop()}")
    elif base == "not": stack.append(f"~{stack.pop()}")
    elif base in CONV: stack.append(f"({CONV[base]}){stack.pop()}")
    elif base in ("call", "callvirt", "newobj"):
        args = [stack.pop() for _ in range(npop)][::-1]
        inst = operand.startswith("!")
        name = operand.lstrip("!").split("(")[0]
        if base == "newobj": e = f"new {name.split('::')[0]}({', '.join(args)})"
        elif inst:
            e = f"{args[0]}.{name.split('::')[1]}({', '.join(args[1:])})"
        else: e = f"{name}({', '.join(args)})"
        if npush: stack.append(e)
        else: emit(e)
    elif base in ("ldftn", "ldvirtftn", "ldtoken"):
        if base == "ldvirtftn": stack.pop()
        stack.append(f"&{operand}")
    elif base in ("box", "unbox.any", "castclass", "isinst", "unbox"): stack.append(f"({base} {operand}){stack.pop()}")
    elif base == "initobj": emit(f"*{stack.pop()} = default({operand})")
    elif base.startswith("ldind"): stack.append(f"*{stack.pop()}")
    elif base.startswith("stind"): v = stack.pop(); a = stack.pop(); emit(f"*{a} = {v}")
    elif base == "newarr": stack.append(f"new {operand}[{stack.pop()}]")
    elif base == "ldobj": stack.append(f"*{stack.pop()}")
    elif base == "stobj": v = stack.pop(); a = stack.pop(); emit(f"*{a} = {v}")
    elif base == "dup":
        t = stack.pop()
        if simple.match(t): stack += [t, t]
        else:
            tmp[0] += 1; emit(f"d{tmp[0]} = {t}"); stack += [f"d{tmp[0]}"] * 2
    elif base == "pop": emit(f"_ = {stack.pop()}")
    elif base in ("br", "leave"):
        if stack: spill()
        depth_at[operand] = len(stack); emit(f"goto {operand}"); dead = True
    elif base in ("brtrue", "brfalse"):
        c = stack.pop()
        if stack: spill()
        depth_at[operand] = len(stack); emit(f"if ({'' if base == 'brtrue' else '!'}{c}) goto {operand}")
    elif base in BR2:
        b = stack.pop(); a = stack.pop()
        if stack: spill()
        depth_at[operand] = len(stack); emit(f"if ({a} {BR2[base]} {b}) goto {operand}")
    elif base == "switch":
        x = stack.pop()
        for k, l in enumerate(operand.split(",")): depth_at[l] = len(stack)
        emit(f"switch ({x}) [{operand}]")
    elif base == "ret":
        emit("return" + (f" {stack.pop()}" if stack else "")); dead = True
    elif base in ("endfinally", "throw", "rethrow"):
        emit(base + (f" {stack.pop()}" if base == "throw" else "")); dead = base != "endfinally"
    else:
        emit(f"?? {op} {operand}")
print("\n".join(header[:1] + out))
