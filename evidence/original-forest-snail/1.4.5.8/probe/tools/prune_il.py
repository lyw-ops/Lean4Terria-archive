#!/usr/bin/env python3
"""Reading aid only: print a method's IL with branches that cannot run for one NPC type removed.
Rules: `ldarg.0; ldfld NPC::type; ldc.i4 N; bne.un T` with N != TYPE jumps to T (lines skipped);
`... beq T` with N != TYPE falls through (pattern dropped); same for NPC::netID (NETID); listed static
bools assumed false (`ldsfld X; brfalse T` -> jump, `ldsfld X; brtrue T` -> dropped).
usage: prune_il.py <file.il> [start-offset] [end-offset]"""
import re, sys
TYPE, NETID = 1, -3
FALSE = {"Terraria.Main::remixWorld", "Terraria.Main::getGoodWorld", "Terraria.Main::noTrapsWorld", "Terraria.Main::notTheBeesWorld",
         "Terraria.Main::vampireSeed", "Terraria.Main::zenithWorld", "Terraria.Main::slimeRain", "Terraria.Main::hardMode",
         "Terraria.Main::drunkWorld", "Terraria.Main::tenthAnniversaryWorld", "Terraria.Main::dontStarveWorld", "Terraria.Main::skipWorld",
         "Skyblock::lowTiles", "Skyblock::noHellstone", "Skyblock::noFossils", "Skyblock::noLifeCrystals",
         "Terraria.GameContent.Events.BirthdayParty::GenuineParty", "Terraria.Main::bloodMoon", "Terraria.Main::eclipse"}
L = [l for l in open(sys.argv[1]).read().splitlines() if l.startswith("  IL_")]
off = [int(l.split()[0][3:], 16) for l in L]
idx = {o: i for i, o in enumerate(off)}
lo = int(sys.argv[2], 16) if len(sys.argv) > 2 else 0
hi = int(sys.argv[3], 16) if len(sys.argv) > 3 else 1 << 30
# branch targets so we can tell whether a skipped region is entered from elsewhere
targets = set()
for l in L:
    m = re.search(r"\b(b\w+|leave)(\.s)?\s+(IL_[0-9a-f]+)", l)
    if m: targets.add(int(m.group(3)[3:], 16))
i = idx.get(lo, 0)
while i < len(L) and off[i] < hi:
    t = [x.split(None, 2) for x in L[i:i + 4]]
    ops = [x[1] if len(x) > 1 else "" for x in t]
    args = [x[2].strip() if len(x) > 2 else "" for x in t]
    if len(t) == 4 and ops[0] == "ldarg.0" and ops[1] == "ldfld" and args[1] in ("Terraria.NPC::type", "Terraria.NPC::netID") and ops[2] == "ldc.i4":
        n = int(args[2]); want = TYPE if args[1].endswith("type") else NETID
        if n != want and ops[3].startswith("bne.un"):
            tgt = int(args[3][3:], 16)
            if tgt > off[i]:
                print("  ...   [%s != %d: skip %s..%s]" % (args[1].split("::")[1], n, L[i].split()[0], args[3])); i = idx[tgt]; continue
        if n != want and ops[3].startswith("beq"):
            i += 4; continue
    if len(t) >= 2 and ops[0] == "ldsfld" and args[0] in FALSE and ops[1].startswith(("brfalse", "brtrue")):
        if ops[1].startswith("brfalse"):
            tgt = int(args[1][3:], 16)
            if tgt > off[i]:
                print("  ...   [%s false: skip %s..%s]" % (args[0].split("::")[1], L[i].split()[0], args[1])); i = idx[tgt]; continue
        else:
            i += 2; continue
    print(L[i] + ("" if off[i] not in targets else "      <-"))
    i += 1
