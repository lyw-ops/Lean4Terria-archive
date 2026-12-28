"""Turn the straight-line RollLuck / flag / assignment IL of Chest.SetupTravelShop_GetItem and _GetPainting into statements.
Statement: (conds, effect). cond atoms: ('roll', k) hit when RollLuck(rarity[k]) == 0; ('flag', name, wanted); ('slot_le', k).
effect: ('set', value) | ('return',) | ('other', text).  Anomalies (branch targets that are not the next statement) are reported."""
import re, sys, json
from pathlib import Path

def load(path):
    ins = []
    for line in Path(path).read_text().splitlines():
        m = re.match(r"\s*IL_(\w+)\s+(\S+)\s*(.*)", line)
        if m:
            ins.append((int(m.group(1), 16), m.group(2), m.group(3).strip()))
    return ins

def parse(path):
    ins = load(path)
    stmts, anomalies = [], []
    i, n = 0, len(ins)
    conds, targets = [], []
    start = 0
    while i < n:
        off, op, arg = ins[i]
        o1 = ins[i + 1] if i + 1 < n else (0, "", "")
        # RollLuck atom
        if op == "ldarg.0" and o1[1] == "ldarg.1" and ins[i + 2][1].startswith("ldc.i4") and ins[i + 3][1] == "ldelem.i4" \
           and "RollLuck" in ins[i + 4][2] and ins[i + 5][1] in ("brtrue.s", "brtrue"):
            conds.append(("roll", int(ins[i + 2][2]))); targets.append(int(ins[i + 5][2].replace("IL_", ""), 16)); i += 6; continue
        if op == "ldsfld" and o1[1] in ("brfalse.s", "brtrue.s", "brfalse", "brtrue"):
            conds.append(("flag", arg.split("::")[-1], o1[1].startswith("brfalse"))); targets.append(int(o1[2].replace("IL_", ""), 16)); i += 2; continue
        if op == "ldarg.3" and ins[i + 1][1].startswith("ldc.i4") and ins[i + 2][1] in ("bgt.s", "bgt"):
            conds.append(("slot_le", int(ins[i + 1][2]))); targets.append(int(ins[i + 2][2].replace("IL_", ""), 16)); i += 3; continue
        if op == "ldarg.3" and ins[i + 1][1].startswith("ldc.i4") and ins[i + 2][1] in ("ble.s", "ble") and ins[i + 3][1] == "ret":
            stmts.append((conds, ("return_if_slot_gt", int(ins[i + 1][2])))); conds, targets = [], []; i += 4; continue
        if op == "ldarg.2" and o1[1].startswith("ldc.i4") and ins[i + 2][1] == "op54":
            end = ins[i + 3][0] if i + 3 < n else -1
            for t in targets:
                if t != end: anomalies.append((off, t, end))
            stmts.append((conds, ("set", int(o1[2])))); conds, targets = [], []; i += 3; continue
        stmts.append((conds, ("other", f"IL_{off:04x} {op} {arg}"))); conds, targets = [], []; i += 1
    return stmts, anomalies

if __name__ == "__main__":
    s, a = parse(sys.argv[1])
    print(len(s), "statements,", len(a), "anomalies"); print(a[:5])
    others = [x for x in s if x[1][0] == "other"]
    print(len(others), "other:", others[:30])
