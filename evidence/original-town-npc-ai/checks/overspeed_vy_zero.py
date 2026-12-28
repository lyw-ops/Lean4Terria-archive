"""Equivalence of mutant `walk-overspeed-x-only` (leaf.json `equivalent`). Exit 0 = every assertion holds.
Run from the leaf directory:  /usr/bin/python3 -I checks/overspeed_vy_zero.py

AI_007_TownEntities IL_26bb..: `if (velocity.Y != 0f) goto IL_2778; velocity = velocity * 0.8f` (Vector2 op_Multiply, both
components). The formal source transcribes it as
    if n.velocity.y == 0 then upd i fun n => { n with velocity := ⟨n.velocity.x * 0.8, n.velocity.y * 0.8⟩ }
and the mutant drops the `* 0.8` on y. Inside that branch y compares equal to 0, and the only binary32 values that compare
equal to zero are +0 and -0 (IEEE 754 §5.11; NaN compares unequal). For both, y * 0.8f is exact and keeps the sign, so the
stored bits are identical: the mutant and the original compute the same state on every input."""
import re, struct, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent.parent
ok = True
def need(c, what):
    global ok
    print(("PASS " if c else "FAIL ") + what); ok &= bool(c)
f32 = lambda x: struct.unpack("<f", struct.pack("<f", x))[0]
bits = lambda x: struct.unpack("<I", struct.pack("<f", x))[0]
il = (HERE / "il/fold-AI_007.txt").read_text().splitlines()
k = next(i for i, l in enumerate(il) if l.strip() == "IL_26bb:")
need(il[k + 1].strip() == "if (&this.velocity.Y !=un 0f) goto IL_2778", "IL_26bb guard: velocity.Y != 0f skips")
need(il[k + 2].strip() == "this.velocity = Vector2::op_Multiply(this.velocity, 0.8f)", "IL: both components scaled by 0.8f")
spec = __import__("json").loads((HERE / "leaf.json").read_text())
src = (HERE.parent.parent / "Lean4Terria/OriginalTownNpcAI.lean").read_text()
orig = "if n.velocity.y == 0 then upd i fun n => { n with velocity := ⟨n.velocity.x * 0.8, n.velocity.y * 0.8⟩ }"
need(src.count(orig) == 1, "formal source has the guarded statement exactly once")
muts = {m["name"]: m for m in __import__("json").loads((HERE / "negatives.json").read_text())["mutants"]}
m = muts["walk-overspeed-x-only"]
need(m["old"] in orig and m["new"] == m["old"].replace("n.velocity.y * 0.8", "n.velocity.y"), "mutant only drops `* 0.8` on y inside that statement")
c = f32(0.8)
for z in (0.0, -0.0):
    need(bits(f32(z * c)) == bits(z), f"bits({z!r} * 0.8f) == bits({z!r}) == {bits(z):#010x}")
# every binary32 that compares == 0: exponent and mantissa zero (subnormals are nonzero, NaN unordered)
need(all((b & 0x7fffffff) != 0 for b in (1, 0x80000001, 0x7fc00000, 0x00800000)), "nonzero subnormal / normal / NaN patterns are not zero")
print("OK" if ok else "FAILED"); sys.exit(0 if ok else 1)
