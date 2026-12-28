from pathlib import Path
import collections, json, struct, sys

p = Path(sys.argv[1])
cases = json.loads((p/'parts-cases.json').read_text())
actual = json.loads((p/'parts-lean.json').read_text())
native = (p/'parts-native.bin').read_bytes()
pointer = 0
counts = collections.Counter()
changed = collections.Counter()
mismatches = []
for i, (case, actual) in enumerate(zip(cases, actual, strict=True)):
    n = 2 if case['op']==12 else 6
    expected = list(struct.unpack_from(f'<{n}I', native, pointer))
    pointer += 4*n
    name = {12:'WaterCollision',13:'StepUp',14:'StepDown'}[case['op']]
    initial = case['velocity'] if n==2 else case['position']+case['velocity']+[case['stepSpeed'],case['gfx']]
    changed[name] += expected != initial
    counts[name] += 1
    if expected != actual:
        mismatches.append((i,name,expected,actual))
assert pointer == len(native)
(p/'parts-mismatches.json').write_text(json.dumps(mismatches, indent=1))
for name in counts:
    failures = sum(1 for _,n,_,_ in mismatches if n == name)
    print(f'{name}: {counts[name]-failures}/{counts[name]} native Float32 matches; {changed[name]} nontrivial')
if mismatches: print(mismatches[:8])
assert not mismatches
