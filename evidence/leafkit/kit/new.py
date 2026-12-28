"""`leafkit new <leaf> --family npc-aistyle:<n>|projectile-ai:<n>|worldgen-pass:<name>|system:<name>`: a ready-to-run
leaf skeleton. Writes (never overwrites) <dir>/ with leaf.json (tier, captures, replay), formal/<Module>.lean (State,
TileView, Callees, step: compiles, does nothing yet), Probe.cs (fixture + entity + original call + state readback),
Replay.lean (fixture checksum, seeded UnifiedRandom port, Callees from the fixture world, field-by-field compare, RNG
draw-count probe), gen_cases.py (seeded cases; types taken from the latest export-defaults table), negatives.json (empty,
with the tier's category plan), INTERFACE.md / REPORT.md stubs. Everything runs end to end at once: the first replay
fails with FIRST MISMATCH until `step` is ported.

`--family worldgen-pass:<pass name>` (an AddPasses name, e.g. "Dunes", "Sand Patches") is different: it produces a WORKING native
probe, not a TODO. Probe.cs = templates/WorldGenPass.cs (generic host: WgInit/WgNewWorld/WgFlags/WgReset/WgRunPass/WgWorld...)
+ ProbeLeaf.cs (the template with PassUnderTest set; RunOriginal runs the real earlier passes, snapshots the world as `in.w0`,
runs the real pass; `out.w1` = world after it, `out.randAfter`). It is concatenated into ONE file because `capture` compiles
exactly ProbeHost.cs + Fixtures.cs + <leaf>/Probe.cs; make_probe.py redoes the concatenation after every edit of ProbeLeaf.cs.
Replay.lean decodes w0 (RLE columns), runs `step`, compares w1 column by column and the RNG draw count. The skeleton `step`
changes nothing, so the first replay reports FIRST MISMATCH ("... columns differ") until the pass is ported.

Callees convention (all families): the formal module never reaches outside itself. Every read of the world and every
original method it calls that is not ported in the same module is a field of `Callees m` (named after the original
method, taking what it takes, returning what it returns plus any state it changes); `step` is generic in `[Monad m]`.
The replay instantiates Callees from the fixture world (and, for unported methods, from values the probe recorded);
integration instantiates them with the real ports. Randomness is not a callee: `step` threads the project's
`Lean4Terria.UnifiedRandom` and the replay checks the draw count via `randAfter`."""
import json, os, re, time
from pathlib import Path
from .common import KIT, LAKE, REPO, rel, dump

F32, I32, BOOL, F64 = "Float32", "Int32", "Bool", "Float"
ENTITY = {
    "npc-aistyle": {
        "kind": "NPC", "export": "NPC", "call": "AI", "tier": "float",
        "doc": "`Terraria.NPC::AI()` for `aiStyle = {n}` (the AI_{n:03d}_* method it dispatches to)",
        "fields": [("position.X", "posX", F32), ("position.Y", "posY", F32), ("velocity.X", "velX", F32), ("velocity.Y", "velY", F32),
                   *[(f"ai[{k}]", f"ai{k}", F32) for k in range(4)], *[(f"localAI[{k}]", f"localAI{k}", F32) for k in range(4)],
                   ("direction", "direction", I32), ("directionY", "directionY", I32), ("spriteDirection", "spriteDirection", I32),
                   ("target", "target", I32), ("timeLeft", "timeLeft", I32), ("life", "life", I32), ("alpha", "alpha", I32),
                   ("rotation", "rotation", F32), ("noGravity", "noGravity", BOOL), ("noTileCollide", "noTileCollide", BOOL),
                   ("netUpdate", "netUpdate", BOOL), ("frameCounter", "frameCounter", F64)]},
    "projectile-ai": {
        "kind": "Projectile", "export": "Projectile", "call": "AI", "tier": "float",
        "doc": "`Terraria.Projectile::AI()` for `aiStyle = {n}` (the AI_{n:03d}* method it dispatches to)",
        "fields": [("position.X", "posX", F32), ("position.Y", "posY", F32), ("velocity.X", "velX", F32), ("velocity.Y", "velY", F32),
                   ("ai[0]", "ai0", F32), ("ai[1]", "ai1", F32), *[(f"localAI[{k}]", f"localAI{k}", F32) for k in range(3)],
                   ("timeLeft", "timeLeft", I32), ("direction", "direction", I32), ("spriteDirection", "spriteDirection", I32),
                   ("rotation", "rotation", F32), ("alpha", "alpha", I32), ("frame", "frame", I32), ("frameCounter", "frameCounter", I32),
                   ("penetrate", "penetrate", I32), ("owner", "owner", I32), ("tileCollide", "tileCollide", BOOL),
                   ("netUpdate", "netUpdate", BOOL), ("active", "active", BOOL)]},
}
FAMILIES = ("npc-aistyle", "projectile-ai", "worldgen-pass", "system")
TILEVIEW = """/-- What the original reads from one tile (fill more fields only if the IL reads them). -/
structure TileView where
  active : Bool
  type : UInt16
  wall : UInt16
  liquid : UInt8
  liquidType : UInt8
  halfBrick : Bool
  slope : UInt8
  deriving Repr, Inhabited, BEq
"""


def camel(s):
    return "".join(w[:1].upper() + w[1:] for w in re.split(r"[^A-Za-z0-9]+", s) if w)


def parse_family(spec):
    fam, _, arg = spec.partition(":")
    if fam not in FAMILIES or not arg:
        raise SystemExit(f"--family must be one of {', '.join(f + ':<n|name>' for f in FAMILIES)}")
    if fam in ENTITY and not arg.isdigit():
        raise SystemExit(f"{fam} needs a numeric aiStyle, e.g. {fam}:3")
    return fam, arg


def default_module(fam, arg):
    if fam == "npc-aistyle":
        return f"Lean4Terria.OriginalNpcAiStyle{int(arg)}"
    if fam == "projectile-ai":
        return f"Lean4Terria.OriginalProjectileAi{int(arg)}"
    return f"Lean4Terria.OriginalWorldGen{camel(arg)}" if fam == "worldgen-pass" else f"Lean4Terria.Original{camel(arg)}"


def types_with_ai(kind, n):
    """Ids whose original SetDefaults sets aiStyle = n, from the newest export-defaults corpus of `kind`."""
    import gzip
    exports = sorted((KIT / "exports").glob(f"{kind}-*/receipt.json"), key=lambda p: p.stat().st_mtime)
    for r in reversed(exports):
        rec = json.loads(r.read_text())
        if not rec.get("ok"):
            continue
        cap = LAKE / rec["captures"][0]["dir"].removeprefix(".lake/") / "corpus.ndjson.gz"
        ids = []
        with gzip.open(cap, "rt") as f:
            for line in f:
                x = json.loads(line)
                if "id" in x["in"] and x.get("out") and x["out"]["f"].get("aiStyle") == n:
                    ids.append((x["in"]["id"], x["out"]["f"].get("height", 0), x["out"]["f"].get("width", 0)))
        return ids, rel(r)
    return [], None


def lean_entity_module(module, fam, n, fields):
    e = ENTITY[fam]
    return "\n".join([
        "import Lean4Terria.UnifiedRandom", "",
        f"/-! {e['doc'].format(n=n)}, Terraria 1.4.5.8 — GENERATED SKELETON by `leafkit new --family {fam}:{n}`.",
        f"Read the IL first: `.lake/leafkit/leafkit il Terraria.{e['kind']} AI` and the AI_{n:03d}* method it calls.",
        "Callees convention: nothing outside this module is called directly; world reads and unported original methods are",
        "fields of `Callees m`; `step` is generic in the monad. Randomness: thread `UnifiedRandom` (no hidden Main.rand). -/", "",
        f"namespace {module}", "open Lean4Terria", "",
        "/-- Entity fields the original reads or writes (keep in sync with STATE in Probe.cs; add every field the IL touches). -/",
        "structure State where", *[f"  {ln} : {lt}" for _, ln, lt in fields], "  deriving Repr, Inhabited", "",
        TILEVIEW,
        "/-- Everything outside this module that the original uses (one field per original method). -/",
        "structure Callees (m : Type → Type) where",
        "  /-- `Main.tile[x, y]` (tile coordinates). -/",
        "  tile : Int → Int → m TileView", "",
        f"/-- One call of the original `{e['kind']}.AI()` with aiStyle {n}. TODO: port the IL; this skeleton changes nothing. -/",
        "def step {m : Type → Type} [Monad m] (c : Callees m) (rng : UnifiedRandom) (s : State) : m (State × UnifiedRandom) := do",
        "  let _ := c", "  pure (s, rng)", "", f"end {module}", ""])


def lean_entity_driver(module, fam, fields):
    def dec(path, lt):
        return {F32: f"f32 st \"{path}\"", I32: f"Int32.ofInt (num st \"{path}\")", BOOL: f"jbool st \"{path}\"",
                F64: f"Float.ofBits (num st \"{path}\").toNat.toUInt64"}[lt]

    def cmp(path, ln, lt):
        if lt == BOOL:
            return (f"  let v := jbool o \"{path}\"\n"
                    f"  unless s.{ln} == v do throw s!\"{path} Lean {{s.{ln}}} native {{v}}\"")
        test = {F32: f"sameF s.{ln} v", F64: f"sameD s.{ln} v", I32: f"s.{ln}.toInt == v"}[lt]
        lean = {F32: f"s.{ln}.toBits", F64: f"s.{ln}.toBits", I32: f"s.{ln}.toInt"}[lt]
        return (f"  let v := num o \"{path}\"\n"
                f"  unless {test} do throw s!\"{path} Lean {{{lean}}} native {{v}}\"")
    return "\n".join([
        "import Lean.Data.Json", "import LeafkitFixtures.World", f"import {module}", "",
        f"/-! GENERATED replay driver for `{module}` (`leafkit new`). Usage: `replay corpus.ndjson[.gz]...`.",
        "Per record: rebuild the fixture world (checksum must equal the original's), seed the UnifiedRandom port, run `step`",
        "with Callees from the fixture, compare every State field (floats by bits, NaN = NaN) and the RNG draw count. -/",
        f"open Lean LeafkitFixtures.World {module}", "",
        "def num (j : Json) (k : String) : Int := (j.getObjValD k).getInt?.toOption.getD 0",
        "def jbool (j : Json) (k : String) : Bool := (j.getObjValD k).getBool?.toOption.getD false",
        "def f32 (j : Json) (k : String) : Float32 := Float32.ofBits (num j k).toNat.toUInt32",
        "def sameF (a : Float32) (bits : Int) : Bool :=",
        "  let b := Float32.ofBits bits.toNat.toUInt32; (a.isNaN && b.isNaN) || a.toBits == bits.toNat.toUInt32",
        "def sameD (a : Float) (bits : Int) : Bool :=",
        "  let b := Float.ofBits bits.toNat.toUInt64; (a.isNaN && b.isNaN) || a.toBits == bits.toNat.toUInt64", "",
        "def corpusLines (path : String) : IO (Array String) := do",
        "  unless path.endsWith \".gz\" do return (← IO.FS.lines path)",
        "  let child ← IO.Process.spawn { cmd := \"/usr/bin/gzip\", args := #[\"-dc\", \"--\", path], stdin := .null, stdout := .piped }",
        "  let mut out : Array String := #[]", "  repeat", "    let l ← child.stdout.getLine", "    if l.isEmpty then break",
        "    out := out.push ((l.replace \"\\n\" \"\").replace \"\\r\" \"\")", "  let rc ← child.wait",
        "  unless rc == 0 do throw (IO.userError s!\"gzip -dc {path} exited {rc}\")", "  return out", "",
        "def stateOf (st : Json) : State :=",
        "  { " + ",\n    ".join(f"{ln} := {dec(p, lt)}" for p, ln, lt in fields) + " }", "",
        "def calleesOf (wd : World) : Callees (Except String) where",
        "  tile x y :=",
        "    if x < 0 || y < 0 || x ≥ wd.w || y ≥ wd.h then throw s!\"tile ({x},{y}) outside the fixture\" else",
        "      let t := wd.get x.toNat y.toNat",
        "      pure { active := t.active, type := t.type, wall := t.wall, liquid := t.liquid, liquidType := t.liquidType,",
        "             halfBrick := t.halfBrick, slope := t.slope }", "",
        "def checkOne (rec : Json) : Except String String := do",
        "  let i := rec.getObjValD \"in\"", "  let out := rec.getObjValD \"out\"",
        "  let thr := (rec.getObjValD \"throws\").compress ++ \" at \" ++ (rec.getObjValD \"throwsAt\").compress",
        "  if out.isNull then throw s!\"native threw {thr}\"",
        "  let wd ← build (← Desc.ofJson? (i.getObjValD \"fixture\"))",
        "  let want := (out.getObjValD \"tilesChecksum\").getStr?.toOption.getD \"\"",
        "  unless toString (checksum wd) == want do throw s!\"fixture checksum Lean {checksum wd} native {want}\"",
        "  let (s, rng) ← step (calleesOf wd) (Lean4Terria.UnifiedRandom.seed (num i \"seed\")) (stateOf (i.getObjValD \"state\"))",
        "  let o := out.getObjValD \"state\"",
        *[cmp(p, ln, lt) for p, ln, lt in fields],
        "  let r := (rng.next 0 1073741824).1",
        "  let nr := num out \"randAfter\"",
        "  unless r == nr do throw s!\"RNG draws differ: next Lean {r} native {nr}\"",
        "  return \"cases\"", "",
        "def main (args : List String) : IO UInt32 := do",
        "  for path in args do", "    let mut n := 0",
        "    for line in (← corpusLines path) do", "      if line.all Char.isWhitespace then continue",
        "      let rec ← IO.ofExcept (Json.parse line)", "      match checkOne rec with", "      | .ok _ => n := n + 1",
        "      | .error e =>", "        let ri := num rec \"i\"", "        let inp := (rec.getObjValD \"in\").compress.take 400",
        "        IO.eprintln s!\"FIRST MISMATCH record {ri}: {e}; input {inp}\"",
        "        return 1", "    IO.println s!\"PASS cases {n}\"", "  return 0", ""])


def probe_entity(fam, n, fields):
    e = ENTITY[fam]
    return "\n".join([
        "using System;", "using System.Collections.Generic;", "using System.Linq;", "",
        f"// GENERATED by `leafkit new --family {fam}:{n}`: one original {e['kind']}.AI() call per case on a shared fixture.",
        "// Case: {\"type\", \"seed\", \"fixture\": {scene,w,h,surface,rock,seed}, \"state\": {path: value}}; state paths missing from the",
        "// case are filled from the entity after SetDefaults, so the corpus \"in\" always holds the full initial state.",
        "static partial class Probe", "{", "    const bool NeedsWorldInit = true;",
        "    static readonly string[] STATE = { " + ", ".join(f'"{p}"' for p, _, _ in fields) + " };",
        "    static readonly Dictionary<string, string> Checksums = new Dictionary<string, string>();", "",
        "    static IEnumerable<Dictionary<string, object>> Generate() { yield break; }   // cases come from gen_cases.py", "",
        "    static Dictionary<string, object> Case(Dictionary<string, object> c)", "    {",
        "        var fx = (Dictionary<string, object>)c[\"fixture\"];",
        "        BuildScene(fx);",
        "        var key = string.Join(\",\", fx.OrderBy(kv => kv.Key).Select(kv => kv.Key + \"=\" + kv.Value));",
        "        if (!Checksums.TryGetValue(key, out var tc)) Checksums[key] = tc = TilesChecksum().ToString();",
        "        StandardPlayer();",
        f"        var e = NewEntity(\"{e['kind']}\", I(c[\"type\"]), 0);",
        "        var st = (Dictionary<string, object>)c[\"state\"];",
        "        foreach (var p in STATE) if (!st.ContainsKey(p)) st[p] = Enc(GetPath(e, p));",
        "        ApplyState(e, st);",
        "        SF(\"Terraria.Main\", \"rand\", New(T(\"Terraria.Utilities.UnifiedRandom\"), I(c[\"seed\"])));",
        f"        e.GetType().GetMethod(\"{e['call']}\", Type.EmptyTypes).Invoke(e, null);",
        "        return new Dictionary<string, object> { [\"state\"] = ReadState(e, STATE), [\"randAfter\"] = RandAfter(), [\"tilesChecksum\"] = tc };",
        "    }", "}", ""])


def gen_cases_entity(fam, n, types, source):
    return f'''"""GENERATED by `leafkit new --family {fam}:{n}`: seeded cases -> cases.ndjson (run: python3 gen_cases.py).
Types with aiStyle {n} (from {source or "no export-defaults table: fill TYPES"}): {len(types)}.
Floats go out as IEEE bits (struct), never as decimals. Extend STATES with the situations the IL distinguishes."""
import json, random, struct

TYPES = {json.dumps([t for t, _, _ in types[:12]])}
HEIGHT = {json.dumps({str(t): h for t, h, _ in types[:12]})}
W, H, SURFACE, ROCK = 200, 150, 60, 90
rnd = random.Random({n * 1000 + 7})


def bits(x):
    return struct.unpack("<I", struct.pack("<f", x))[0]


def case(t, scene, dx, vx, vy, ai0):
    h = HEIGHT.get(str(t), 40)
    return {{"type": t, "seed": rnd.randrange(1, 2**31 - 1),
            "fixture": {{"scene": scene, "w": W, "h": H, "surface": SURFACE, "rock": ROCK, "seed": 42}},
            "state": {{"position.X": bits((W // 2 + dx) * 16.0), "position.Y": bits(SURFACE * 16.0 - h),
                      "velocity.X": bits(vx), "velocity.Y": bits(vy), "ai[0]": bits(ai0)}}}}


cases = []
for t in TYPES:
    for scene in ("flat", "house", "pool"):
        for _ in range(8):
            cases.append(case(t, scene, rnd.randrange(-25, 25), rnd.choice([0.0, 1.5, -2.25, 3.0]), rnd.choice([0.0, -4.0, 2.5]),
                              float(rnd.choice([0, 1, 10, 60, 200]))))
with open("cases.ndjson", "w") as f:
    for c in cases:
        f.write(json.dumps(c, sort_keys=True) + "\\n")
print(len(cases), "cases")
'''


WG_TILE_FIELDS = (("type", "UInt16"), ("wall", "UInt16"), ("liquid", "UInt8"), ("sTileHeader", "UInt16"), ("bTileHeader", "UInt8"),
                  ("bTileHeader2", "UInt8"), ("bTileHeader3", "UInt8"), ("frameX", "Int16"), ("frameY", "Int16"))


def worldgen_parts(arg, module):
    """Lean module skeleton + replay driver for the worldgen-pass probe (in.w0 / out.w1 whole-map RLE, see WgWorld())."""
    tile = "\n".join(f"  {n} : {t} := 0" for n, t in WG_TILE_FIELDS)
    mod = "\n".join([
        "import Lean4Terria.UnifiedRandom", "",
        f"/-! WorldGen pass `{arg}` of Terraria 1.4.5.8 — GENERATED SKELETON by `leafkit new --family worldgen-pass:{arg}`.",
        "Read the IL: `.lake/leafkit/leafkit il 'Terraria.WorldGen/<>c' '<AddPasses>b__285_N'` (N = the pass's position; the pass name",
        "is in the AddPasses IL) and port its body. Callees convention: world reads/writes and unported original methods are fields",
        "of `Callees m`; `step` is generic in the monad; randomness is the threaded `UnifiedRandom`.",
        "Tile fields are the nine `WgWorld()` records per tile: `sTileHeader`/`bTileHeader*` hold active, slope, wires, color, ... as bits",
        "(decode them in your port where the IL tests `active()`, `halfBrick()`, ...). Statics the pass reads (Main.worldSurface, GenVars.*,",
        "SecretSeed flags) are not tiles: record them in ProbeLeaf.cs (`c[\"env\"] = ...` before the pass runs) and put them in `Env`. -/", "",
        f"namespace {module}", "open Lean4Terria", "",
        "/-- One `Terraria.Tile`, the nine fields the probe snapshots. -/", "structure Tile where", tile,
        "  deriving Repr, Inhabited, BEq", "",
        "/-- Values the pass reads from statics (add fields as the IL needs them; filled by the replay from `in`). -/",
        "structure Env where", "  maxTilesX : Int", "  maxTilesY : Int", "  deriving Repr, Inhabited", "",
        "/-- Everything outside this module the original uses (one field per original method / world access). -/",
        "structure Callees (m : Type → Type) where",
        "  /-- `Main.tile[x, y]`. -/", "  tile : Int → Int → m Tile",
        "  /-- `Main.tile[x, y] = t` (whole-tile write). -/", "  setTile : Int → Int → Tile → m Unit", "",
        f"/-- The original pass `{arg}`. TODO: port; this skeleton changes nothing. -/",
        "def step {m : Type → Type} [Monad m] (c : Callees m) (e : Env) (rng : UnifiedRandom) : m UnifiedRandom := do",
        "  let _ := c", "  let _ := e", "  pure rng", "", f"end {module}", ""])
    drv = "\n".join([
        "import Lean.Data.Json", f"import {module}", "",
        f"/-! GENERATED replay driver for `{module}` (`leafkit new --family worldgen-pass:{arg}`). Per corpus record: decode `in.w0` (the native world",
        "after the real earlier passes), run `step` on it (Callees read/write that world), compare the whole map with `out.w1` column by column",
        "(all nine tile fields, run-length encoded exactly like the probe's WgWorld) and the RNG draw count (`out.randAfter`). -/",
        f"open Lean {module}", "",
        "def num (j : Json) (k : String) : Int := (j.getObjValD k).getInt?.toOption.getD 0",
        "def arr (j : Json) (k : String) : Array Json := (j.getObjValD k).getArr?.toOption.getD #[]", "",
        "structure World where", "  w : Nat", "  h : Nat", "  tiles : Array Tile   -- x-major: index x * h + y", "",
        "/-- One run `n,type,wall,liquid,sTH,bTH,bTH2,bTH3,fx,fy`. -/",
        "def parseRun (s : String) : Option (Nat × Tile) :=",
        "  match s.splitOn \",\" |>.map String.toInt? with",
        "  | [some n, some ty, some wl, some lq, some sth, some b1, some b2, some b3, some fx, some fy] =>",
        "    some (n.toNat, { type := UInt16.ofNat ty.toNat, wall := UInt16.ofNat wl.toNat, liquid := UInt8.ofNat lq.toNat,",
        "                     sTileHeader := UInt16.ofNat sth.toNat, bTileHeader := UInt8.ofNat b1.toNat, bTileHeader2 := UInt8.ofNat b2.toNat,",
        "                     bTileHeader3 := UInt8.ofNat b3.toNat, frameX := Int16.ofInt fx, frameY := Int16.ofInt fy })",
        "  | _ => none", "",
        "def decodeWorld (cols : Array Json) (w h : Nat) : Except String World := do",
        "  if cols.size != w then throw s!\"world has {cols.size} columns, expected {w}\"",
        "  let mut tiles : Array Tile := Array.mkEmpty (w * h)",
        "  for c in cols do",
        "    let mut n := 0",
        "    for r in (c.getStr?.toOption.getD \"\").splitOn \";\" do",
        "      if r.isEmpty then continue",
        "      match parseRun r with",
        "      | none => throw s!\"bad run {r}\"",
        "      | some (k, t) =>",
        "        for _ in [0:k] do tiles := tiles.push t",
        "        n := n + k",
        "    if n != h then throw s!\"column has {n} tiles, expected {h}\"",
        "  return { w, h, tiles }", "",
        "def encodeColumn (wd : World) (x : Nat) : String := Id.run do",
        "  let mut out := \"\"",
        "  let mut n := 0",
        "  let mut prev : Tile := default",
        "  for y in [0:wd.h] do",
        "    let t := wd.tiles[x * wd.h + y]!",
        "    if n > 0 && t != prev then",
        "      out := out ++ runStr n prev",
        "      n := 0",
        "    prev := t",
        "    n := n + 1",
        "  if n > 0 then out := out ++ runStr n prev",
        "  return out",
        "where",
        "  runStr (n : Nat) (t : Tile) : String :=",
        "    s!\"{n},{t.type},{t.wall},{t.liquid},{t.sTileHeader},{t.bTileHeader},{t.bTileHeader2},{t.bTileHeader3},{t.frameX},{t.frameY};\"", "",
        "def compareWorld (wd : World) (cols : Array Json) : Except String Unit := do",
        "  let mut bad : Array Nat := #[]",
        "  let mut first := \"\"",
        "  for x in [0:wd.w] do",
        "    let want := (cols[x]!).getStr?.toOption.getD \"\"",
        "    let got := encodeColumn wd x",
        "    if got != want then",
        "      if bad.isEmpty then first := s!\"Lean {got.take 300} native {want.take 300}\"",
        "      bad := bad.push x",
        "  unless bad.isEmpty do",
        "    throw s!\"world: {bad.size} columns differ, first {bad[0]!} (also {bad.toList.take 10}): {first}\"", "",
        "abbrev M := StateT World (Except String)", "",
        "def callees : Callees M where",
        "  tile x y := do",
        "    let wd ← get",
        "    if x < 0 || y < 0 || x ≥ (wd.w : Int) || y ≥ (wd.h : Int) then throw s!\"tile ({x},{y}) outside the world\"",
        "    pure wd.tiles[x.toNat * wd.h + y.toNat]!",
        "  setTile x y t := do",
        "    let wd ← get",
        "    if x < 0 || y < 0 || x ≥ (wd.w : Int) || y ≥ (wd.h : Int) then throw s!\"setTile ({x},{y}) outside the world\"",
        "    set { wd with tiles := wd.tiles.set! (x.toNat * wd.h + y.toNat) t }", "",
        "def checkOne (rec : Json) : Except String Unit := do",
        "  let i := rec.getObjValD \"in\"", "  let out := rec.getObjValD \"out\"",
        "  let thr := (rec.getObjValD \"throws\").compress",
        "  if out.isNull then throw s!\"native threw {thr}\"",
        "  let w := (num i \"w\").toNat", "  let h := (num i \"h\").toNat",
        "  let w0 ← decodeWorld (arr i \"w0\") w h",
        "  let env : Env := { maxTilesX := w, maxTilesY := h }",
        "  let (rng, w1) ← (step callees env (Lean4Terria.UnifiedRandom.seed (num i \"seed\"))).run w0",
        "  compareWorld w1 (arr out \"w1\")",
        "  let r := (rng.next 0 1073741824).1",
        "  let nr := num out \"randAfter\"",
        "  unless r == nr do throw s!\"RNG draws differ: next Lean {r} native {nr}\"", "",
        "def main (args : List String) : IO UInt32 := do",
        "  for path in args do",
        "    let lines := (← IO.Process.output { cmd := \"/usr/bin/gzip\", args := #[\"-dcf\", \"--\", path] }).stdout.splitOn \"\\n\"",
        "    let mut n := 0",
        "    for line in lines do", "      if line.all Char.isWhitespace then continue",
        "      let rec ← IO.ofExcept (Json.parse line)", "      match checkOne rec with", "      | .ok _ => n := n + 1",
        "      | .error e =>", "        let ri := num rec \"i\"",
        "        let sd := num (rec.getObjValD \"in\") \"seed\"",
        "        IO.eprintln s!\"FIRST MISMATCH record {ri}: {e}; input seed {sd}\"",
        "        return 1",
        "    IO.println s!\"PASS cases {n}\"", "  return 0", ""])
    cases = f'''"""GENERATED by `leafkit new --family worldgen-pass:{arg}`: seeded cases -> cases.ndjson (python3 gen_cases.py).
One case = one native world: the real earlier passes run, w0 is the input snapshot, the real pass `{arg}` runs, w1 is its result.
flags: drunk remix getGood notTheBees dontStarve tenth noSurface surfaceIsInSpace dualDungeons surfaceIsDesert skyblock.
Add the seeds/flags/sizes the pass's branches need (small 4200x1200, medium 6400x1800, large 8400x2400)."""
import json
S = {{"w": 4200, "h": 1200}}
cases = [
    *[dict(seed=k, flags={{}}, **S) for k in (42, 123456, -777, 2024)],
    dict(seed=9, flags={{"drunk": True}}, **S),
    dict(seed=31337, flags={{}}, w=6400, h=1800),
]
with open("cases.ndjson", "w") as f:
    for c in cases:
        f.write(json.dumps(c, sort_keys=True) + "\\n")
print(len(cases), "cases")
'''
    return mod, drv, cases


def generic_parts(fam, arg, module):
    world = fam == "worldgen-pass"
    mod = "\n".join([
        "import Lean4Terria.UnifiedRandom", "",
        f"/-! {'WorldGen pass `' + arg + '`' if world else 'System `' + arg + '`'} of Terraria 1.4.5.8 — GENERATED SKELETON by "
        f"`leafkit new --family {fam}:{arg}`.",
        ("Find the pass in the IL: `.lake/leafkit/leafkit il Terraria.WorldGen GenerateWorld` → `AddGenerationPass(\"" + arg +
         "\", …)`; port its body." if world else "Name the original method(s) in leaf.json originalMethods; port their IL."),
        "Callees convention: world reads/writes and unported original methods are fields of `Callees m`. -/", "",
        f"namespace {module}", "open Lean4Terria", "",
        TILEVIEW,
        "/-- Everything outside this module that the original uses. -/",
        "structure Callees (m : Type → Type) where",
        "  tile : Int → Int → m TileView",
        *(["  /-- `Main.tile[x, y]` writes (only the fields the pass sets). -/", "  setTile : Int → Int → TileView → m Unit"] if world else []),
        "",
        f"/-- The original {'pass' if world else 'system step'}. TODO: port; this skeleton does nothing. -/",
        "def step {m : Type → Type} [Monad m] (c : Callees m) (rng : UnifiedRandom) : m UnifiedRandom := do",
        "  let _ := c", "  pure rng", "", f"end {module}", ""])
    drv = "\n".join([
        "import Lean.Data.Json", "import LeafkitFixtures.World", f"import {module}", "",
        f"/-! GENERATED replay driver for `{module}`: rebuild the fixture, run `step` on it (Callees read/write the fixture",
        "world), require the original's tile checksum after the call and the same RNG draw count. -/",
        f"open Lean LeafkitFixtures.World {module}", "",
        "def num (j : Json) (k : String) : Int := (j.getObjValD k).getInt?.toOption.getD 0", "",
        "abbrev M := StateT World (Except String)", "",
        "def callees : Callees M where",
        "  tile x y := do",
        "    let wd ← get",
        "    if x < 0 || y < 0 || x ≥ wd.w || y ≥ wd.h then throw s!\"tile ({x},{y}) outside the fixture\"",
        "    let t := wd.get x.toNat y.toNat",
        "    pure { active := t.active, type := t.type, wall := t.wall, liquid := t.liquid, liquidType := t.liquidType,",
        "           halfBrick := t.halfBrick, slope := t.slope }",
        *(["  setTile x y v := do",
           "    let wd ← get",
           "    if x < 0 || y < 0 || x ≥ wd.w || y ≥ wd.h then throw s!\"setTile ({x},{y}) outside the fixture\"",
           "    let upd : FTile → FTile := fun t => { t with active := v.active, type := v.type, wall := v.wall, liquid := v.liquid, liquidType := v.liquidType, halfBrick := v.halfBrick, slope := v.slope }",
           "    set (wd.modify x.toNat y.toNat upd)"] if world else []),
        "",
        "def checkOne (rec : Json) : Except String String := do",
        "  let i := rec.getObjValD \"in\"", "  let out := rec.getObjValD \"out\"",
        "  if out.isNull then throw \"native threw\"",
        "  let wd ← build (← Desc.ofJson? (i.getObjValD \"fixture\"))",
        "  let before := (out.getObjValD \"tilesChecksumBefore\").getStr?.toOption.getD \"\"",
        "  unless toString (checksum wd) == before do throw s!\"fixture checksum Lean {checksum wd} native {before}\"",
        "  let (rng, wd') ← (step callees (Lean4Terria.UnifiedRandom.seed (num i \"seed\"))).run wd",
        "  let after := (out.getObjValD \"tilesChecksumAfter\").getStr?.toOption.getD \"\"",
        "  unless toString (checksum wd') == after do",
        "    let ch := (out.getObjValD \"changed\").compress.take 300",
        "    throw s!\"tiles after: Lean {checksum wd'} native {after}; native changed {ch}\"",
        "  let r := (rng.next 0 1073741824).1",
        "  let nr := num out \"randAfter\"",
        "  unless r == nr do throw s!\"RNG draws differ: next Lean {r} native {nr}\"",
        "  return \"cases\"", "",
        "def main (args : List String) : IO UInt32 := do",
        "  for path in args do",
        "    let lines := (← IO.Process.output { cmd := \"/usr/bin/gzip\", args := #[\"-dcf\", \"--\", path] }).stdout.splitOn \"\\n\"",
        "    let mut n := 0",
        "    for line in lines do", "      if line.all Char.isWhitespace then continue",
        "      let rec ← IO.ofExcept (Json.parse line)", "      match checkOne rec with", "      | .ok _ => n := n + 1",
        "      | .error e =>", "        let ri := num rec \"i\"", "        IO.eprintln s!\"FIRST MISMATCH record {ri}: {e}\"", "        return 1",
        "    IO.println s!\"PASS cases {n}\"", "  return 0", ""])
    probe = "\n".join([
        "using System;", "using System.Collections.Generic;", "using System.Linq;", "",
        f"// GENERATED by `leafkit new --family {fam}:{arg}`. Case: {{\"seed\", \"fixture\": {{...}}}}. Fill RunOriginal().",
        "static partial class Probe", "{", "    const bool NeedsWorldInit = true;", "",
        "    static IEnumerable<Dictionary<string, object>> Generate() { yield break; }   // cases come from gen_cases.py", "",
        "    static void RunOriginal(Dictionary<string, object> c)", "    {",
        ("        // e.g. WorldGen pass body: seed WorldGen's generator, then invoke the pass (find it in GenerateWorld's IL)." if world
         else "        // call the original method(s) once."),
        f"        throw new NotImplementedException(\"leafkit new: fill RunOriginal for {arg}\");", "    }", "",
        "    static Dictionary<string, object> Case(Dictionary<string, object> c)", "    {",
        "        BuildScene((Dictionary<string, object>)c[\"fixture\"]);",
        "        var before = TilesChecksum().ToString(); var snap = SnapshotTiles();",
        "        SF(\"Terraria.Main\", \"rand\", New(T(\"Terraria.Utilities.UnifiedRandom\"), I(c[\"seed\"])));",
        "        RunOriginal(c);",
        "        return new Dictionary<string, object> { [\"tilesChecksumBefore\"] = before, [\"tilesChecksumAfter\"] = TilesChecksum().ToString(),",
        "            [\"changed\"] = TilesChanged(snap, 200), [\"randAfter\"] = RandAfter() };", "    }", "}", ""])
    cases = f'''"""GENERATED by `leafkit new --family {fam}:{arg}`: seeded cases -> cases.ndjson (python3 gen_cases.py)."""
import json, random
rnd = random.Random(20261120)
with open("cases.ndjson", "w") as f:
    for scene in ("flat", "house", "pool", "cave"):
        for _ in range(4):
            f.write(json.dumps({{"seed": rnd.randrange(1, 2**31 - 1),
                                "fixture": {{"scene": scene, "w": 200, "h": 150, "surface": 60, "rock": 90, "seed": 42}}}}, sort_keys=True) + "\\n")
'''
    return mod, drv, probe, cases


WG_PASS_PLACEHOLDER = '"TODO pass name"'


def make_probe_py(gen_rel):
    return (f'''"""Probe.cs = leafkit worldgen-pass host + this leaf's ProbeLeaf.cs. Run after EVERY edit of ProbeLeaf.cs (python3 make_probe.py):
`leafkit capture` compiles exactly ProbeHost.cs, Fixtures.cs and <leaf>/Probe.cs, so the generic host is concatenated into Probe.cs."""
from pathlib import Path
here = Path(__file__).resolve().parent
gen = (here / {gen_rel!r}).read_text()
leaf = (here / "ProbeLeaf.cs").read_text()
(here / "Probe.cs").write_text(gen + "\\n" + leaf)
print("Probe.cs", len(gen) + len(leaf), "bytes")
''')


def new_leaf(name, family, module=None, tier=None, directory=None):
    fam, arg = parse_family(family)
    module = module or default_module(fam, arg)
    d = Path(directory) if directory else LAKE / f"original-{name}"
    d = d.resolve()
    if d.exists():
        raise SystemExit(f"{rel(d)} exists; `leafkit new` never overwrites")
    d.mkdir(parents=True)
    src = d / "formal" / (module.replace(".", "/") + ".lean")
    src.parent.mkdir(parents=True)
    tier = tier or ENTITY.get(fam, {}).get("tier", "float")
    source = None
    if fam in ENTITY:
        n = int(arg); e = ENTITY[fam]
        types, source = types_with_ai(e["export"], n)
        src.write_text(lean_entity_module(module, fam, n, e["fields"]))
        (d / "Replay.lean").write_text(lean_entity_driver(module, fam, e["fields"]))
        (d / "Probe.cs").write_text(probe_entity(fam, n, e["fields"]))
        (d / "gen_cases.py").write_text(gen_cases_entity(fam, n, types, source))
        methods = [f"Terraria.{e['kind']}::AI (aiStyle {n})"]
    elif fam == "worldgen-pass":
        types = []
        mod, drv, cases = worldgen_parts(arg, module)
        gen_src = KIT / "templates/WorldGenPass.cs"
        leaf_part = (KIT / "templates/WorldGenPassLeaf.cs").read_text()
        assert leaf_part.count(WG_PASS_PLACEHOLDER) == 1, "WorldGenPassLeaf.cs: PassUnderTest placeholder changed"
        leaf_part = leaf_part.replace(WG_PASS_PLACEHOLDER, json.dumps(arg))
        src.write_text(mod); (d / "Replay.lean").write_text(drv); (d / "gen_cases.py").write_text(cases)
        (d / "ProbeLeaf.cs").write_text(leaf_part)
        (d / "make_probe.py").write_text(make_probe_py(os.path.relpath(gen_src, d) if d.is_relative_to(REPO) else str(gen_src)))
        (d / "Probe.cs").write_text(gen_src.read_text() + "\n" + leaf_part)           # what make_probe.py produces
        methods = [f"Terraria.WorldGen pass \"{arg}\" (WorldGen/<>c.<AddPasses>b__285_N)"]
    else:
        types = []
        mod, drv, probe, cases = generic_parts(fam, arg, module)
        src.write_text(mod); (d / "Replay.lean").write_text(drv); (d / "Probe.cs").write_text(probe); (d / "gen_cases.py").write_text(cases)
        methods = [f"Terraria.WorldGen pass \"{arg}\"" if fam == "worldgen-pass" else f"TODO: original method(s) of {arg}"]
    from .tier import tiers
    t = tiers()[tier]
    arches = t["arches"]
    leaf = {"leaf": f"{fam}:{arg}", "family": fam, "familyArg": arg, "tier": tier, "formal": [module],
            "sources": {module: str(src.relative_to(d))}, "driver": "Replay.lean", "probe": "Probe.cs", "patch": None,
            "captures": [{"name": "main", "cases": "cases.ndjson", "timeout": 3600}],
            "replay": [{"name": a, "args": ["{corpus:main-" + a + "}"]} for a in arches], "pins": {},
            "negatives": "negatives.json", "equivalent": {}, "holes": {}, "scanAllow": {},
            "originalMethods": methods, "types": [t for t, _, _ in types], "typesFrom": source,
            "scope": "TODO", "limits": [],
            "evidence": ["gen_cases.py", "cases.ndjson", *(["ProbeLeaf.cs", "make_probe.py"] if fam == "worldgen-pass" else [])],
            "generated": {"by": "leafkit new", "time": time.strftime("%Y-%m-%dT%H:%M:%S")}}
    dump(d / "leaf.json", leaf)
    dump(d / "negatives.json", {"_plan": f"tier {tier}: >= {t['minMutants']} controls over >= {t['minCategories']} categories "
                                         f"{dict(t.get('requiredCategories', {}))}; categories: branch compare boundary constant "
                                         "order state flag arith float callee (kit/tier.py). Check with `leafkit tier`.",
                                "mutants": []})
    (d / "INTERFACE.md").write_text(f"# {module} — interface (TODO before release)\n\nCallers: what to pass, Callees to supply, "
                                    "preconditions, what the result means.\n")
    (d / "REPORT.md").write_text(f"# {fam}:{arg} — report (TODO before release)\n\nCoverage, limits, original quirks found.\n")
    return {"leaf": name, "dir": rel(d), "family": fam, "arg": arg, "module": module, "formal": rel(src), "tier": tier,
            "types": [t for t, _, _ in types], "typesFrom": source,
            "files": sorted(rel(p) for p in d.rglob("*") if p.is_file()),
            "next": ["python3 gen_cases.py", "leafkit capture <dir> main", "leafkit build <dir> b1", "leafkit replay <dir> b1",
                     "port step until replay passes", "negatives.json + leafkit tier <dir>", "leafkit negatives <dir> n1",
                     "leafkit release <dir> --build b1 --negatives n1", "leafkit verify <dir>"]}
