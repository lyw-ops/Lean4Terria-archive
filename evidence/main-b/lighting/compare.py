"""Compare JointLighting run output (Lean runtime) with JointProbe native output; I lines are Lean-only info.
    python3 -I compare.py LEAN NATIVE"""
import sys
lean = [l for l in open(sys.argv[1]).read().splitlines() if not l.startswith("I ")]
nat = open(sys.argv[2]).read().splitlines()
mism, cells = 0, 0
for i, (a, b) in enumerate(zip(lean, nat)):
    if a.startswith("Q ") and b.startswith("Q "):
        ta, tb = a.split(), b.split()
        cells += len(ta) - 5
        bad = [(k, x, y) for k, (x, y) in enumerate(zip(ta, tb)) if x != y]
        if bad or len(ta) != len(tb):
            mism += 1
            print(f"line {i+1} Q: {len(bad)} cells differ (len {len(ta)} vs {len(tb)}); first {bad[:5]}")
    elif a != b:
        mism += 1
        if mism <= 12:
            print(f"line {i+1}:\n  lean   {a[:300]}\n  native {b[:300]}")
if len(lean) != len(nat):
    mism += 1
    print("length", len(lean), len(nat))
print(f"records={len(lean)} queriedCells={cells} mismatches={mism}")
sys.exit(1 if mism else 0)
