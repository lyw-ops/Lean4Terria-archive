"""Generate the Lean constant tables of OriginalWorldGenPlan mechanically from the dumped CIL:
GenPassNameID..cctor (ldstr / stsfld pairs), PassLegacy..cctor second dictionary (_weightMap: ldstr / ldc.r4 / Add),
and the AddPasses legacy order (GenPassNameID field, <AddPasses>b__285_N). Prints Lean source to stdout."""
import glob, re, struct, sys
def il(pat):
    f = glob.glob(pat)[0]
    return [l.rstrip('\n')[9:] for l in open(f) if l.startswith('IL_')]
names = {}
ins = il('dumpsel-65hlmfac/il/*GenPassNameID..cctor*')
for a, b in zip(ins, ins[1:]):
    if a.startswith('ldstr ') and b.startswith('stsfld'):
        names[b.split('::')[-1]] = a[6:].strip('"')
w = il('dumpsel-dep33p1d/il/*PassLegacy..cctor*')
start = max(i for i, s in enumerate(w) if s.startswith('newobj'))  # second dictionary
maps = []
for i in range(start, len(w) - 2):
    if w[i].startswith('ldstr ') and w[i + 1].startswith('ldc.r4 '):
        v = float(w[i + 1].split()[1]); bits = struct.unpack('<I', struct.pack('<f', v))[0]
        assert struct.unpack('<f', struct.pack('<I', bits))[0] == v or repr(struct.unpack('<f', struct.pack('<I', bits))[0])
        maps.append((w[i][6:].strip('"'), bits, w[i + 1].split()[1]))
keys = [k for k, _, _ in maps]; assert len(keys) == len(set(keys)), 'duplicate weight keys'
a = il('dumpsel-dep33p1d/il/*WorldGen.AddPasses*')
order = []; cur = None
for s in a:
    m = re.search(r'GenPassNameID::(\w+)', s)
    if m: cur = m.group(1)
    m = re.search(r'ldftn .*<AddPasses>b__285_(\d+)', s)
    if m: order.append((cur, int(m.group(1))))
q = lambda s: '"' + s.replace('\\', '\\\\').replace('"', '\\"') + '"'
print('/-- `Terraria.ID.GenPassNameID` (field, value) from `.cctor` 100671617, in CIL order. -/')
print('def genPassNameIds : Array (String × String) := #[')
print(',\n'.join(f'  ({q(k)}, {q(v)})' for k, v in names.items()) + ']')
print()
print('/-- `PassLegacy._weightMap` (the dictionary `GetWeight` reads) from `.cctor` 100677016: key and')
print('`Single` bits, in `Add` order (decimal literal of each `ldc.r4` in a comment). -/')
print('def legacyWeightMap : Array (String × UInt32) := #[')
print('\n'.join(f'  ({q(k)}, 0x{b:08X}){"," if i + 1 < len(maps) else "]"} -- {t}' for i, (k, b, t) in enumerate(maps)))
print()
print('/-- `AddPasses` 100667780 legacy registrations: (`GenPassNameID` field, lambda `<AddPasses>b__285_N`). -/')
print('def addPassesLegacy : Array (String × Nat) := #[')
print(',\n'.join(f'  ({q(f)}, {n})' for f, n in order) + ']')
print(f'-- counts: names={len(names)} weights={len(maps)} legacy={len(order)}', file=sys.stderr)
