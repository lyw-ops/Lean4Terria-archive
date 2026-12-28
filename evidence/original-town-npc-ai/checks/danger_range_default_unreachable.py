"""Evidence that the `200f` default danger range of AI_007_TownEntities (IL_13b2..13d1) is never used by an NPC the
formal `update` accepts, so mutant `danger-range-200` (200 -> 250) survives for that reason; declared as a hole in
leaf.json. Exit 0 = every assertion holds.  Run from the leaf directory:
    /usr/bin/python3 -I checks/danger_range_default_unreachable.py

IL facts (folded listing il/fold-AI_007.txt of the installed Terraria.exe 1.4.5.8):
  1. V_19 = 200f; if (Sets.DangerDetectRange[this.type] == -1) keep it; else V_19 = (float)Sets.DangerDetectRange[type].
     V_20 = V_19 (250 only for a talked-to attackType-3 type below 250).
  2. The formal `update` fails unless the NPC is townNPC, aiStyle 7 and not `unsupportedType` (formal source).
Native facts: the survey record of every corpus (NPCID.Sets.DangerDetectRange after Main.Initialize_TileAndNPCData2 /
SetDefaults, as the game uses it) and the leafkit NPC defaults export (SetDefaults of every id, receipt-checked):
  3. every id with townNPC && aiStyle == 7 that is not unsupportedType has DangerDetectRange != -1; the only townNPC
     aiStyle-7 id with -1 is 37 (Old Man), which is unsupportedType.
Hence the default is unreachable inside the declared scope (town NPCs of the formal module)."""
import gzip, hashlib, json, re, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent.parent
ok = True
def need(c, what):
    global ok
    print(("PASS " if c else "FAIL ") + what); ok &= bool(c)
il = [l.strip() for l in (HERE / "il/fold-AI_007.txt").read_text().splitlines()]
k = il.index("V_19 = 200f")
need(il[k + 1] == "if (Sets.DangerDetectRange[this.type] == -1) goto IL_13d1"
     and il[k + 2] == "V_19 = (float)Sets.DangerDetectRange[this.type]", "IL: V_19 = 200 only when DangerDetectRange[type] == -1")
src = (HERE.parent.parent / "Lean4Terria/OriginalTownNpcAI.lean").read_text()
need("let range : Float32 := let r := w.tables.dangerDetectRange n.type; if r == -1 then 200 else f r" in src, "formal: same default")
m = re.search(r"def unsupportedType \(t : Int\) : Bool :=\s*#\[([0-9,\s]+)\]\.contains t", src)
need(m is not None, "formal: unsupportedType list found")
uns = {int(x) for x in m.group(1).replace("\n", " ").split(",")}
need('if unsupportedType n.type || !n.townNPC || n.aiStyle != 7 then fail' in src, "formal: update rejects non-town / non-aiStyle-7 / unsupported NPCs")
# the native table, from every capture of this leaf (main + extra, both architectures)
tables = []
for c in sorted(HERE.glob("captures/*/corpus.ndjson*")):
    op = gzip.open if c.name.endswith(".gz") else open
    with op(c, "rt") as f:
        for line in f:
            r = json.loads(line)
            if r["in"].get("kind") == "survey":
                tables.append((c.parent.name, r["out"]["dangerDetectRange"])); break
need(tables and all(t == tables[0][1] for _, t in tables), f"DangerDetectRange identical in {len(tables)} captures")
ddr = tables[0][1]
# SetDefaults of every NPC id: the leafkit export (its receipt pins the corpus)
exp = HERE.parent / "leafkit/exports/NPC-1.4.5.8"
rc = json.loads((exp / "receipt.json").read_text())
corp = sorted(exp.glob("captures/npc-arm64-*/corpus.ndjson.gz"))[-1]
cap = json.loads((corp.parent / "capture.json").read_text())
need(cap.get("corpusGzSha256") == hashlib.sha256(corp.read_bytes()).hexdigest(), f"export corpus {corp.parent.name} matches its capture.json")
town = []
for line in gzip.open(corp, "rt"):
    r = json.loads(line)
    f = (r.get("out") or {}).get("f")
    if f and f.get("townNPC") and f.get("aiStyle") == 7 and r["in"]["id"] >= 0:
        town.append(r["in"]["id"])
need(len(town) >= 30, f"{len(town)} townNPC aiStyle-7 ids in the export")
minus = [t for t in town if ddr[t] == -1]
need(minus == [37] and 37 in uns, f"ids with DangerDetectRange -1: {minus} (all unsupportedType)")
inscope = [t for t in town if t not in uns]
need(all(ddr[t] != -1 for t in inscope), f"every in-scope type has its own range: " + ", ".join(f"{t}:{ddr[t]}" for t in inscope))
print("OK" if ok else "FAILED"); sys.exit(0 if ok else 1)
