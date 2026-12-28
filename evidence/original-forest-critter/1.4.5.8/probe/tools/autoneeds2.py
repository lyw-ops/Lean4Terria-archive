#!/usr/bin/env python3
"""Loop: interpreter on frames FIRST..FIRST+2 of a short capture; add the static / array / getter it reports missing to
needs2.json (kind from the assembly metadata; nested 'Sets' resolved by trying the candidate types in the host); re-capture.
usage: autoneeds2.py [rounds]"""
import sys, os, json, subprocess, re, shutil
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "tools")); sys.path.insert(0, HERE)
from cil_probe import Assembly, T_FIELD, T_METHOD
EXE = os.path.expanduser("~/Library/Application Support/Steam/steamapps/common/Terraria/Terraria.app/Contents/Resources/TerrariaServer.exe")
asm = Assembly(EXE)
KIND = {0x02: "bool", 0x08: "i32", 0x0C: "f32", 0x0D: "f64", 0x05: "u8", 0x06: "i16", 0x07: "u16", 0x0E: "str", 0x0B: "i64", 0x0A: "i64", 0x09: "u32"}
NESTED = {"Spawner": "Terraria.NPC+Spawner", "CurrentFrameFlags": "Terraria.Main+CurrentFrameFlags", "Skyblock": "Terraria.WorldGen+Skyblock"}
SETS = ["Terraria.ID.NPCID+Sets", "Terraria.ID.TileID+Sets", "Terraria.ID.WallID+Sets", "Terraria.ID.ItemID+Sets", "Terraria.ID.ProjectileID+Sets", "Terraria.ID.BuffID+Sets"]
def field_sig(full):
    for rid in range(1, asm.rows[T_FIELD] + 1):
        if asm.field_name(rid) == full: return asm.blob_at(asm.row(T_FIELD, rid)[2])
def host_has_array(aq, f, kind):
    from forestlib import CStream, setup, run_named, SOURCE, WORK
    s = CStream(); w = os.path.join(WORK, "probe_arr.wld"); shutil.copyfile(SOURCE, w); os.chmod(w, 0o644)
    setup(s, w, []); s.dump_arr("x", aq, f, kind)
    try: run_named("probe_arr", s); ok = True
    except SystemExit: ok = False
    os.remove(w); return ok
rounds = int(sys.argv[1]) if len(sys.argv) > 1 else 30
LAST = sys.argv[2] if len(sys.argv) > 2 else "152"
F0, F1 = (sys.argv[3], sys.argv[4]) if len(sys.argv) > 4 else ("148", "150")
for r in range(rounds):
    p = subprocess.run([sys.executable, os.path.join(HERE, "critter_interp.py"), os.path.join(HERE, "work", "cr_short.json"), F0, F1], capture_output=True, text=True, cwd=HERE)
    mo = re.search(r"Missing: NPC field (\S+)", p.stdout + p.stderr)
    if mo:
        f = mo.group(1); sig = field_sig("Terraria.NPC::" + f) or field_sig("Terraria.Entity::" + f)
        k = "vec2" if sig and sig[1] == 0x11 else KIND.get(sig[1]) if sig else None
        if k is None: print("npc field kind?", f); break
        n2 = json.load(open(os.path.join(HERE, "needs2.json"))); n2.setdefault("others", []).append([f, k]); print("+ others", f, k)
        json.dump(n2, open(os.path.join(HERE, "needs2.json"), "w"), indent=0)
        c = subprocess.run([sys.executable, os.path.join(HERE, "critter_capture.py"), "cr_short", LAST, "replica"], capture_output=True, text=True, cwd=HERE)
        if c.returncode: print(c.stdout[-1500:], c.stderr[-1500:]); break
        continue
    mp = re.search(r"Missing: player field (\S+)", p.stdout + p.stderr)
    if mp:
        f = mp.group(1); sig = field_sig("Terraria.Player::" + f)
        k = "vec2" if sig and sig[1] == 0x11 else KIND.get(sig[1]) if sig else None
        if k is None: print("player field kind?", f, sig and hex(sig[1])); break
        n2 = json.load(open(os.path.join(HERE, "needs2.json"))); n2.setdefault("player", []).append([f, k]); print("+ player", f, k)
        json.dump(n2, open(os.path.join(HERE, "needs2.json"), "w"), indent=0)
        c = subprocess.run([sys.executable, os.path.join(HERE, "critter_capture.py"), "cr_short", LAST, "replica"], capture_output=True, text=True, cwd=HERE)
        if c.returncode: print(c.stdout[-1500:], c.stderr[-1500:]); break
        continue
    m = re.search(r"Missing: (static|getter) (\S+)", p.stdout + p.stderr)
    if not m: print((p.stdout + p.stderr)[-1500:]); break
    what, name = m.groups(); t, f = name.rsplit("::", 1)
    n2 = json.load(open(os.path.join(HERE, "needs2.json")))
    if what == "getter":
        for tt, mm, rid, rva in asm.methods():
            if tt == t and mm == f:
                sig = asm.blob_at(asm.row(T_METHOD, rid)[4]); rk = {0x02: "bool", 0x08: "i32"}.get(sig[2])
        n2["getters"].append([NESTED.get(t, t), f, rk]); print("+ getter", t, f, rk)
    else:
        if t == "Sets":
            sig = None; aq = None
            for cand in SETS:
                for kind in ("bool", "int"):
                    if host_has_array(cand, f, kind): aq = (cand, kind); break
                if aq: break
            if not aq: print("cannot resolve", name); break
            n2["arrays"].append([aq[0], f, aq[1]]); print("+ array", aq[0], f, aq[1])
        else:
            sig = field_sig(name)
            if sig is None: print("no field", name); break
            if sig[1] == 0x1D:
                n2["arrays"].append([NESTED.get(t, t), f, "bool" if sig[2] == 0x02 else "int"]); print("+ array", t, f)
            else:
                k = KIND.get(sig[1])
                if sig[1] == 0x11: k = "vec2"          # value-type statics met so far are Vector2s
                if not k: print("kind?", name, hex(sig[1])); break
                n2["statics"].append([NESTED.get(t, t), f, k]); print("+ static", t, f, k)
    json.dump(n2, open(os.path.join(HERE, "needs2.json"), "w"), indent=0)
    c = subprocess.run([sys.executable, os.path.join(HERE, "critter_capture.py"), "cr_short", LAST, "replica"], capture_output=True, text=True, cwd=HERE)
    if c.returncode: print(c.stdout[-1500:], c.stderr[-1500:]); break
