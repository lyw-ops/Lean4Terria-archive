"""Parse ArmorSetBonuses.Initialize (IL dump) into sets.json: every registered set bonus with its
benefit method, text key, part type and the item triples / builder calls, in registration order."""
import json, re
from pathlib import Path
HERE = Path(__file__).resolve().parent
sets, stack, cur = [], [], None
for line in (HERE / "il/ArmorSetBonuses.Initialize.il").read_text().split("\n"):
    m = re.match(r"\s*IL_\w+\s+(\S+)\s*(.*)", line)
    if not m:
        continue
    op, arg = m.groups()
    if op.startswith("ldc.i4"):
        stack.append(int(arg))
    elif op == "ldstr":
        stack.append(arg.strip("'"))
    elif op == "ldftn":
        stack.append(("fn", arg))
    elif op in ("call", "callvirt"):
        name = arg.split("::")[-1]
        if name.startswith("Create"):
            cur = dict(benefit=[x for x in stack if isinstance(x, tuple)][-1][1].split("::")[1].split("(")[0],
                       key=[x for x in stack if isinstance(x, str)][-1], partType=[x for x in stack if isinstance(x, int)][-1], calls=[])
            stack = []
        elif name.startswith("Add") and cur is not None:
            sets.append(cur); cur = None; stack = []
        elif cur is not None:
            cur["calls"].append(dict(method=name.split("(")[0], signature=name, args=[x for x in stack if isinstance(x, int)]))
            stack = []
(HERE / "sets.json").write_text(json.dumps(sets, indent=1) + "\n")
print(len(sets), "sets;", sorted({c["signature"] for s in sets for c in s["calls"]}))
print({s["partType"] for s in sets})
for s in sets:
    if s["benefit"] in ("Wood","Copper","Tin","Iron","Lead","Silver","Tungsten","Gold","Platinum","Cactus","Pumpkin","MetalTier1","MetalTier2","Mining","Rain","Gladiator","Snow","Angler","Pink","Fossil","Jungle","Meteor","Necro","Shadow","Crimson","Obsidian","Bee","Molten","Ninja"):
        print(s["benefit"], s["key"], s["partType"], [(c["method"], c["args"]) for c in s["calls"]][:6])
print([s["benefit"] for s in sets])
