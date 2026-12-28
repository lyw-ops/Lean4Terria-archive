"""Targeted water-decay counterexamples for the Mono gate.

For an explicit `_random` seed, BlurLine's water factor at physical index i is
r = Next(98, 100) of `_random.WithModifier((ulong)(long)i)` divided by 100f (FastRandom transcribed
from the CIL, same as the released module). A source value A at index 0 of a 1-wide, all-water
column is decayed once into index 1: Single semantics give f32(A * f32(w * r)); a runtime that
keeps the two products in double gives f32(A * (w * r)). This script picks A per channel so the two
differ, writes targets.txt (seed + three channel bits per line) for the native probe, and
targets.json with both predictions. The NATIVE run, not this script, is the evidence."""
import json, random, struct
M, ADD, MASK = 25214903917, 11, (1 << 48) - 1
f32 = lambda x: struct.unpack('<f', struct.pack('<f', x))[0]
bits = lambda x: struct.unpack('<I', struct.pack('<f', x))[0]
def nxt(s): return (s * M + ADD) & MASK
def with_mod(seed, m): return nxt(m & ((1 << 64) - 1)) ^ seed
def next_bits(s, b):
    s = nxt(s); return (s >> ((48 - b) & 63)) & 0xFFFFFFFF, s
def to_i32(u): return u - (1 << 32) if u & 0x80000000 else u
def next_max(s, mx):  # Next(2): power-of-two branch
    v, s = next_bits(s, 31); return (mx * to_i32(v)) >> 31, s
def r_at(seed, i):
    n, _ = next_max(with_mod(seed, i), 2)
    return f32(f32(float(98 + n)) / f32(100.0))
water = [f32(f32(c) * f32(0.91)) for c in (0.88, 0.96, 1.015)]
gen = random.Random(20261119)
seeds = [0, 1, 12345, 0xFFFFFFFFFFFF, 0xBAB2DFB46C26] + [gen.getrandbits(48) for _ in range(7)]
rows, out = [], []
for seed in seeds:
    r = r_at(seed, 0)
    chans = []
    for w in water:
        while True:
            a = f32(gen.uniform(0.05, 3.0))
            single, double = f32(a * f32(w * r)), f32(a * (w * r))
            if single != double: break
        chans.append(dict(source=bits(a), singleChain=bits(single), doubleChain=bits(double)))
    out.append(dict(seed=seed, r=bits(r), channels=chans))
    rows.append(f"{seed} " + " ".join(str(c['source']) for c in chans))
open("targets.txt", "w").write("\n".join(rows) + "\n")
open("targets.json", "w").write(json.dumps(out, indent=1) + "\n")
print(len(rows), "targets; r values", sorted({o['r'] for o in out}))
