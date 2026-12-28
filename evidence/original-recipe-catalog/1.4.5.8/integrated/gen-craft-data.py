"""Pack the runtime's crafting prefix pools and tooltip labels into a Lean data module."""
from collections import defaultdict
from pathlib import Path
import json

here = Path(__file__).resolve().parent
repo = here.parents[3]
catalog = json.loads((here.parent / "out/catalog.json").read_text())
prefixes = json.loads((here / "prefixes.json").read_text())
by_pool = defaultdict(list)
for item, pool in prefixes["pools"].items():
    by_pool[tuple(pool)].append(int(item))
assert sum(map(len, by_pool.values())) == 440


def array(ns):
    return "#[" + ", ".join(map(str,ns)) + "]"


def labels(kind, table):
    return [f"{kind}|{k}|{v}" for k,v in table.items()]

rows = labels('I', catalog["itemNames"]) + [f"G|{g['id']}|{g['text']}" for g in catalog["groups"]]
assert all('\n' not in row and '\r' not in row for row in rows)
strings = " ++\n  ".join(json.dumps("\n".join(rows[i:i+250])+"\n", ensure_ascii=False) for i in range(0,len(rows),250))

pools = ",\n".join(f"    ({array(ids)},\n      {array(pool)})" for pool, ids in by_pool.items())
blocked = ",\n".join(f"    ({i}, {array(p)})" for i,p in prefixes["excluded"].items())
path = repo / "Lean4Terria/OriginalRecipeCatalog/CraftData.lean"
path.write_text(f'''/-! From Terraria 1.4.5.8's runtime recipe catalog and `Item.GetRollablePrefixes`. -/

namespace Lean4Terria.OriginalRecipeCatalog.CraftData

def reducedNaturalChance : Array UInt8 := {array(prefixes["reduced"])}

def pools : Array (Array UInt16 × Array UInt8) :=
  #[
{pools}]

def rejected : Array (UInt16 × Array UInt8) :=
  #[
{blocked}]

def labels : String :=
  {strings}

end Lean4Terria.OriginalRecipeCatalog.CraftData
''')
