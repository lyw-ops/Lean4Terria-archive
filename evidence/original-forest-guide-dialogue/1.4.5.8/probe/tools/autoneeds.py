#!/usr/bin/env python3
"""Loop: replay with the interpreter; when it reports a missing static / getter / array, add it to needs.json (kind from
the field signature in the assembly) and re-capture.  usage: autoneeds.py <scenario> [max_rounds]"""
import sys, os, json, subprocess, re
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "tools"))
from cil_probe import Assembly, T_FIELD
EXE = os.path.expanduser("~/Library/Application Support/Steam/steamapps/common/Terraria/Terraria.app/Contents/Resources/TerrariaServer.exe")
asm = Assembly(EXE)
NESTED = {"Spawner": "Terraria.NPC+Spawner", "CurrentFrameFlags": "Terraria.Main+CurrentFrameFlags", "Skyblock": "Terraria.WorldGen+Skyblock"}
KIND = {0x02: "bool", 0x08: "i32", 0x0C: "f32", 0x0D: "f64", 0x05: "u8", 0x06: "i16", 0x07: "u16"}
def field_kind(full):
    for rid in range(1, asm.rows[T_FIELD] + 1):
        if asm.field_name(rid) == full:
            sig = asm.blob_at(asm.row(T_FIELD, rid)[2]); t = sig[1]
            if t == 0x1D: return "arr:" + ("bool" if sig[2] == 0x02 else "int")
            return KIND.get(t, "?%02x" % t)
    return None
sc = sys.argv[1]; rounds = int(sys.argv[2]) if len(sys.argv) > 2 else 20
for r in range(rounds):
    p = subprocess.run([sys.executable, "-I", os.path.join(HERE, "replay_py.py"), os.path.join(HERE, "work", sc + ".json")], capture_output=True, text=True, cwd=HERE)
    needs = json.load(open(os.path.join(HERE, "needs.json")))
    mp = re.search(r"Missing: player field (\S+)", p.stderr)
    if mp:
        k = field_kind("Terraria.Player::" + mp.group(1))
        if k not in ("bool", "i32", "f32"): print("player field kind?", mp.group(1), k); break
        needs["player"].append([mp.group(1), k]); print("+ player", mp.group(1), k)
        json.dump(needs, open(os.path.join(HERE, "needs.json"), "w"), indent=0)
        c = subprocess.run([sys.executable, os.path.join(HERE, "capture.py"), sc], capture_output=True, text=True, cwd=HERE)
        if c.returncode: print(c.stdout[-2000:], c.stderr[-2000:]); break
        continue
    m = re.search(r"Missing: (static|getter) (\S+)", p.stderr)
    if not m: print(p.stdout[-3000:], p.stderr[-3000:]); break
    what, name = m.groups()
    t, f = name.rsplit("::", 1)
    aq = NESTED.get(t, t)
    if what == "getter":
        from cil_probe import T_METHOD
        rk = None
        for tt, mm, rid, rva in asm.methods():
            if tt == t and mm == f:
                sig = asm.blob_at(asm.row(T_METHOD, rid)[4]); rk = {0x02: "bool", 0x08: "i32"}.get(sig[2])
        if rk is None: print("getter type?", name); break
        needs["getters"].append([aq, f, rk]); print("+ getter", aq, f, rk)
    else:
        k = field_kind(name)
        if k is None: print("no such field", name); break
        if k.startswith("arr:"): needs["arrays"].append([aq, f, k[4:]]); print("+ array", aq, f, k)
        elif k.startswith("?"): print("unsupported field type", name, k); break
        else: needs["statics"].append([aq, f, k]); print("+ static", aq, f, k)
    json.dump(needs, open(os.path.join(HERE, "needs.json"), "w"), indent=0)
    c = subprocess.run([sys.executable, os.path.join(HERE, "capture.py"), sc], capture_output=True, text=True, cwd=HERE)
    if c.returncode: print(c.stdout[-2000:], c.stderr[-2000:]); break
