"""Convert documented native captures into exact Lean literals, preserving float bit patterns."""
from pathlib import Path
import json

here = Path(__file__).resolve().parent
def atom(x):
    if isinstance(x, bool):
        return "true" if x else "false"
    if isinstance(x, str) and x.startswith("0x"):
        return x
    return str(x)

def tup(xs):
    return "(" + ", ".join(map(atom, xs)) + ")"

def array(xs):
    return "#[" + ", ".join(xs) + "]"

def bits(obj):
    return ["0x" + value for key in ("position_bits", "velocity_bits") for value in obj[key]]

def drop(d):
    return tup([d["active"], d["type"], d["stack"], *bits(d), d["wet"], d["wetCount"],
                d["lavaWet"], d["honeyWet"], d["shimmerWet"], max(0, d["timeSinceItemSpawned"])])

def frame(f):
    p = f["player"]
    player = tup([*bits(p), p["wet"], p["wetCount"], p["honeyWet"], p["itemTime"], p["itemAnimation"]])
    target = "none" if f["target"] is None else f"some ⟨{f['target'][0]}, {f['target'][1]}⟩"
    fluid = "none" if "liquid" not in f else "some " + tup(f["liquid"])
    inv = array(map(tup, f["inv"]))
    return ("{ left := %s, right := %s, target := %s, fluid := %s, player := %s, inventory := %s, items := %s }"
            % (atom("Left" in f["keys"]), atom("Right" in f["keys"]), target, fluid, player,
               inv, array(map(drop, f["items"]))))

names = ("honey_pickup", "pour_then_burn")
cases = []
for name in names:
    d = json.loads((here / (name + ".json")).read_text())
    tiles = array(tup((t["x"], t["y"], t["type"], t.get("active",True))) for t in d["tiles"])
    rows = ",\n    ".join(frame(f) for f in d["frames"])
    cases.append(f'''set_option maxRecDepth 100000 in
def {name} : Scenario := {{
  name := "{name}"
  position := ⟨{d['stand'] * 16}, {d['floor'] * 16 - 42}⟩
  tiles := {tiles}
  liquids := {array(map(tup, d['liquids']))}
  spawns := {array(map(tup, d['spawns']))}
  inventory := {array(map(tup, d['inventory']))}
  liveLiquid := {atom(d['liquid_ticks'])}
  frames := #[
    {rows}] }}
''')
cases.append("def scenarios : Array Scenario := " + array(names))
(here / "Mixed.lean").write_text((here / "MixedCore.lean").read_text().replace("-- SCENARIOS", "\n".join(cases)))
