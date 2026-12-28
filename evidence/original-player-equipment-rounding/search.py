"""Search equipment-only states (accessory slots 3..7, Aglet 285 / Anklet of the Wind 212 with move
speed prefixes 73..76 or none) in which adding the Aglet's 0.05 in double precision and rounding gives
other bits than the single-precision addition. Pure IEEE arithmetic; the native runs decide."""
import itertools, json, struct
f32 = lambda x: struct.unpack('<f', struct.pack('<f', x))[0]   # round a double to binary32
bits = lambda x: struct.unpack("<I", struct.pack("<f", float(x)))[0]
PREFIX = {0: None, 73: f32(0.01), 74: f32(0.02), 75: f32(0.03), 76: f32(0.04)}
ITEMS = {0: None, 285: f32(0.05), 212: f32(0.1)}
choices = [(i, p) for i in ITEMS for p in PREFIX if not (i == 0 and p)]
found = []
# start: 1 (ResetEffects), or 1 plus what a buff step may have added before UpdateEquips
STARTS = [f32(1)] + [f32(f32(1) + f32(k * 0.05)) for k in range(1, 11)] + [f32(f32(1) * f32(0.5)), f32(f32(1) * f32(0.75))]
for start, combo in itertools.product(STARTS, itertools.product(choices, repeat=5)):
    if not any(i == 285 for i, p in combo):
        continue
    single = start
    for i, p in combo:                      # prefixes first, in slot order (GrantPrefixBenefits)
        if p:
            single = f32(single + PREFIX[p])
    double = single
    for i, p in combo:                      # then ApplyEquipFunctional in slot order
        if i == 285:
            single = f32(single + f32(0.05))
            double = f32(float(double) + 0.05)
        elif i == 212:
            single = f32(single + f32(0.1)); double = f32(double + f32(0.1))
    if bits(single) != bits(double):
        found.append(dict(startBits=bits(start), slots=[[3 + k, i, p] for k, (i, p) in enumerate(combo) if i], nativeSingleExpectedBits=bits(single), mutantDoubleExpectedBits=bits(double)))
print(len(found), "states differ out of", len(STARTS) * len(choices) ** 5, "; with the plain start 1.0:", sum(1 for x in found if x["startBits"] == bits(f32(1))))
json.dump(found, open("search-results.json", "w"), indent=1)
print(found[:5])
