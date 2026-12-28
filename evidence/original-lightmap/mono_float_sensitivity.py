"""How often would the water decay `acc * (water * r)` differ if a runtime evaluated the CIL
float chain in double precision (Mono without float32 mode) instead of Single after every op
(RyuJIT/.NET 8, and Mono with the float32 optimisation)? Every other LightMap float site is a
single binary operation whose operands are Singles, where double-then-round equals Single."""
import random, struct, json
f32 = lambda x: struct.unpack('<f', struct.pack('<f', x))[0]
styles = [(0.88, 0.96, 1.015), (0.94, 0.85, 1.01), (0.84, 0.95, 1.015), (0.9, 0.86, 1.01), (0.84, 0.99, 1.01),
          (0.83, 0.93, 0.98), (1, 0.88, 0.84), (0.83, 1, 1), (0.95, 0.98, 0.85), (0.9, 1, 1.02)]
factors = sorted({f32(f32(c) * f32(0.91)) for s in styles for c in s})
rs = [f32(f32(98.0) / f32(100.0)), f32(f32(99.0) / f32(100.0))]
gen = random.Random(1119)
total = diff = 0
for _ in range(200000):
    acc = f32(gen.uniform(0.0185, 3.0))
    for w in factors:
        for r in rs:
            single = f32(acc * f32(w * r))
            double = f32(acc * (w * r))  # w*r exact in double; acc*(w*r) rounded once to double, then to Single
            total += 1
            diff += single != double
print(json.dumps({"samples": total, "differentBits": diff, "fraction": diff / total}))
