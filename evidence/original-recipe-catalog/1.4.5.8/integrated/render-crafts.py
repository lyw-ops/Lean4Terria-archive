"""Render the original crafting button captures as Lean fixtures."""
from pathlib import Path
import json
import sys

here = Path(__file__).resolve().parent
names = [n.stem for n in sorted(here.glob("*.json")) if isinstance(d := json.loads(n.read_text()), dict) and "batches" in d.get("case",{})]
if len(sys.argv)>1:
    names = sys.argv[1:]

def value(a):
    if isinstance(a,bool): return "true" if a else "false"
    if isinstance(a,(tuple,list)): return "(" + ", ".join(map(value,a)) + ")"
    return str(a) if not isinstance(a,str) else a

def array(values):
    return "#[" + ", ".join(map(value,values)) + "]"

bn = dict(bank=".piggyBank",bank2=".safe",bank3=".defendersForge",bank4=".voidVault")

def snapshot(d):
    return ("{ inventory := %s, mouse := %s, chests := %s, banks := %s }"
            % (array(d["inventory"]),value(d["mouse"]),
               array((k,array(slots)) for k,slots in d["chests"].items()),
               array((bn[k],array(slots)) for k,slots in d["banks"].items())))

definitions = []
for name in names:
    data = json.loads((here / f"{name}.json").read_text())
    sc = data["case"]
    opened = "none" if "chest" not in sc else f"some {sc['chest']}"
    definitions.append(f'''set_option maxRecDepth 100000 in
def {name} : Case := {{
  name := "{name}"
  index := {sc['index']}
  batches := {array(sc['batches'])}
  seed := {data['seed']}
  position := ⟨{data['position'][0]}, {data['position'][1]}⟩
  near := {value(sc.get('nearby',True))}
  opened := {opened}
  tiles := {array(data["tiles"])}
  before := {snapshot(data['start'])}
  after := {array(map(snapshot,data['states']))}
  available := {array(data['available'])}
  nextRand := {data['nextRand']} }}
''')
definitions.append("def cases : Array Case := " + array(names))
(here / "CraftReplay.lean").write_text((here / "CraftCore.lean").read_text().replace("-- CASES", "\n".join(definitions)))
