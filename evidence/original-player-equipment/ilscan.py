"""Constants an IL method compares its item type against: equality constants, range comparisons and
decoded switch tables (index base, targets, default = the branch that follows the switch).
usage as a module: scan(path) -> dict(eq=set, ranges=[(op, k)], switches=[(base, [targets], default)])"""
import re
from pathlib import Path

def instructions(path):
    out = []
    for line in Path(path).read_text().split("\n"):
        m = re.match(r"\s*IL_(\w+)\s+(\S+)\s*(.*)", line)
        if m:
            out.append((int(m.group(1), 16), m.group(2), m.group(3).strip()))
    return out

def scan(path):
    ins = instructions(path)
    eq, ranges, switches = set(), [], []
    for k, (off, op, arg) in enumerate(ins):
        if op.startswith("ldc.i4") and re.fullmatch(r"-?\d+", arg or ""):
            v = int(arg)
            nxt = ins[k + 1][1] if k + 1 < len(ins) else ""
            nxt2 = ins[k + 2][1] if k + 2 < len(ins) else ""
            # A comparison counts unless the other operand is visibly a field other than Item::type
            # (for example Main::curMusic or Item::prefix); locals and arguments count.
            before = ins[k - 1] if k else (0, "", "")
            foreign = before[1] in ("ldfld", "ldsfld") and not before[2].endswith("Item::type")
            if foreign:
                pass
            elif nxt.startswith(("beq", "bne", "ceq")):
                eq.add(v)
            elif nxt.startswith(("blt", "bgt", "ble", "bge", "clt", "cgt")):
                ranges.append((nxt, v))
            elif nxt == "sub" and nxt2 == "switch":
                targets = [int(t.replace("IL_", ""), 16) for t in re.findall(r"IL_\w+", ins[k + 2][2])]
                if not targets and re.fullmatch(r"\d+", ins[k + 2][2]):
                    targets = [-1] * int(ins[k + 2][2])      # this disassembler prints only the entry count
                follow = ins[k + 3] if k + 3 < len(ins) else None
                default = int(follow[2].replace("IL_", ""), 16) if follow and follow[1].startswith("br") and "IL_" in follow[2] else (follow[0] if follow else None)
                switches.append((v, targets, default))
        if op == "switch" and not (k >= 2 and ins[k - 1][1] == "sub"):
            targets = [int(t.replace("IL_", ""), 16) for t in re.findall(r"IL_\w+", arg)]
            follow = ins[k + 1] if k + 1 < len(ins) else None
            default = int(follow[2].replace("IL_", ""), 16) if follow and follow[1].startswith("br") and "IL_" in follow[2] else (follow[0] if follow else None)
            switches.append((0, targets, default))
    return dict(eq=eq, ranges=ranges, switches=switches)

def branches(path, item):
    """Why `item` might take a type-specific path in the method: list of reasons (empty = none found)."""
    r = scan(path)
    why = []
    if item in r["eq"]:
        why.append("equality")
    for base, targets, default in r["switches"]:
        if base <= item < base + len(targets) and targets[item - base] != default:
            why.append(f"switch base {base}")
    return why

if __name__ == "__main__":
    import sys
    r = scan(sys.argv[1])
    print(len(r["eq"]), "equality constants;", len(r["switches"]), "switches", [(b, len(t)) for b, t, d in r["switches"]][:40])
    print("range comparisons:", sorted(set(r["ranges"]))[:80])
