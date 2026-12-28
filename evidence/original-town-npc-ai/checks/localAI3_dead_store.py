"""Equivalence of mutant `walk-turn-localAI3` (leaf.json `equivalent`). Exit 0 = every assertion holds.
Run from the leaf directory:  /usr/bin/python3 -I checks/localAI3_dead_store.py

AI_007_TownEntities IL_2a57..2ae3: when position.X == localAI[3] (and no wet jump, V_81) the walker turns and stores
localAI[3] = (float)V_78 (V_78 = 180, IL line `V_78 = 180`); then IL_2a90 `if (!V_70) goto IL_2ad6` and IL_2ad6 stores
localAI[3] = -1f. V_70 is the drowning test (AI_007_TownEntities_CheckIfWillDrown); the formal walk state stops at the
liquid boundary when it holds (`if drowning then stop .liquid "AI_007 walk: drowning"`), so on every transcribed path the
180 is overwritten before anything reads it. In the formal source the overwrite is the very next statement at the same
level as the `if`, so the store the mutant changes (180 -> 120) is dead: original and mutant compute the same state."""
import json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent.parent
ok = True
def need(c, what):
    global ok
    print(("PASS " if c else "FAIL ") + what); ok &= bool(c)
il = [l.strip() for l in (HERE / "il/fold-AI_007.txt").read_text().splitlines()]
need("V_78 = 180" in il, "IL: V_78 = 180")
k = il.index("IL_2a57:")
need(il[k + 1:k + 6] == ["if (&this.position.X !=un this.localAI[3]) goto IL_2a90", "if (V_81) goto IL_2a90",
                         "this.direction = (this.direction * -1)", "this.netUpdate = 1", "this.localAI[3] = (float)V_78"],
     "IL_2a57: turn at the remembered x stores localAI[3] = V_78")
j = il.index("IL_2a90:")
need(il[j + 1] == "if (!V_70) goto IL_2ad6", "IL_2a90: not drowning (V_70 false) jumps to IL_2ad6")
d = il.index("IL_2ad6:")
need(il[d + 1] == "this.localAI[3] = -1f" and il[d + 2] == "IL_2ae3:", "IL_2ad6 stores localAI[3] = -1f")
need(any("V_70 = s0" in l for l in il) and "d1 = this.AI_007_TownEntities_CheckIfWillDrown(V_70)" in il, "V_70 is the CheckIfWillDrown flag")
src = (HERE.parent.parent / "Lean4Terria/OriginalTownNpcAI.lean").read_text().splitlines()
store = "upd i fun n => { n with direction := n.direction * -1, netUpdate := true, localAI3 := 180 }"
idx = [i for i, l in enumerate(src) if l.strip() == store]
need(len(idx) == 1, "formal: the turn store appears once")
i = idx[0]
guard = src[i - 1]
need(guard.strip() == "if n.position.x == n.localAI3 then", "formal: guarded by position.x == localAI3")
nxt = src[i + 1]
ind = lambda s: len(s) - len(s.lstrip())
need(nxt.strip() == "upd i fun n => { n with localAI3 := -1 }" and ind(nxt) == ind(guard),
     "formal: the next statement, at the level of the `if`, overwrites localAI3 := -1 unconditionally")
w = next(k for k, l in enumerate(src) if l.strip().startswith("walkState (w : World)"))
dr = next(k for k in range(w, i) if src[k].strip() == 'if drowning then stop .liquid "AI_007 walk: drowning"')
need(w < dr < i, "formal: the drowning path (V_70) stops at the liquid boundary before the turn")
m = {m["name"]: m for m in json.loads((HERE / "negatives.json").read_text())["mutants"]}["walk-turn-localAI3"]
need(m["old"] == store and m["new"] == store.replace("180", "120"), "mutant changes only the dead constant")
print("OK" if ok else "FAILED"); sys.exit(0 if ok else 1)
