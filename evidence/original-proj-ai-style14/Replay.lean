import Lean.Data.Json
import LeafkitFixtures.World
import Lean4Terria.OriginalProjAiStyle14
import Lean4Terria.UnifiedRandom

/-! Replay driver for `Lean4Terria.OriginalProjAiStyle14` (Glowstick, aiStyle 14). Usage: `replay corpus.ndjson[.gz]...`.

A record is one case: `traj` (`Projectile.NewProjectile` + the original `Projectile.Update` loop) or `single` (one direct
`Projectile.AI()` call). Either way `out.frames` holds one entry per original `Projectile.AI()` call, recorded by Cecil hooks:
  (a `refuse` record has no original call: one pre row of a type/aiStyle outside the claim, `step` must answer `none`)
  pre / post   the modeled projectile fields before and after the call (array, order = `out.fields`)
  touched      names of fields the Glowstick path must not touch that changed anyway (must be empty)
  rawBefore / rawAfter / peek   Main.rand raw draw counter at entry and exit, and the next Next(2^30) from a copy of the state
Per frame the driver feeds `pre` to the Lean `step`, then compares every modeled field (floats by bits, NaN = NaN), requires the
original to have drawn no random number inside the call (`rawAfter = rawBefore`, `step` threads no generator) and compares the
`UnifiedRandom` position (Lean burns the draws the original's other code made between two calls, then compares the next draw). -/
open Lean LeafkitFixtures.World Lean4Terria.OriginalProjAiStyle14

def num (j : Json) (k : String) : Int := (j.getObjValD k).getInt?.toOption.getD 0
def sameF (a : Float32) (bits : Int) : Bool :=
  let b := Float32.ofBits bits.toNat.toUInt32; (a.isNaN && b.isNaN) || a.toBits == bits.toNat.toUInt32

def corpusLines (path : String) : IO (Array String) := do
  unless path.endsWith ".gz" do return (← IO.FS.lines path)
  let child ← IO.Process.spawn { cmd := "/usr/bin/gzip", args := #["-dc", "--", path], stdin := .null, stdout := .piped }
  let mut out : Array String := #[]
  repeat
    let l ← child.stdout.getLine
    if l.isEmpty then break
    out := out.push ((l.replace "\n" "").replace "\r" "")
  let rc ← child.wait
  unless rc == 0 do throw (IO.userError s!"gzip -dc {path} exited {rc}")
  return out

def arr (j : Json) (k : String) : Array Json := (j.getObjValD k).getArr?.toOption.getD #[]
def ri (a : Array Json) (i : Nat) : Int := (a[i]!).getInt?.toOption.getD 0
def rb (a : Array Json) (i : Nat) : Bool := (a[i]!).getBool?.toOption.getD false
def rf (a : Array Json) (i : Nat) : Float32 := Float32.ofBits (ri a i).toNat.toUInt32

def expectedFields : Array String :=
  #["type", "aiStyle", "velocity.X", "velocity.Y", "ai[0]", "rotation", "netUpdate"]

def stateOfRow (a : Array Json) : State :=
  { type := Int32.ofInt (ri a 0), aiStyle := Int32.ofInt (ri a 1), velX := rf a 2, velY := rf a 3, ai0 := rf a 4,
    rotation := rf a 5, netUpdate := rb a 6 }

/-- Name of the first modeled field of `s` that differs from the recorded row. -/
def firstDiff (s : State) (a : Array Json) : Option String :=
  let checks : Array (String × Bool × String × String) := #[
    ("type", s.type.toInt == ri a 0, toString s.type.toInt, toString (ri a 0)),
    ("aiStyle", s.aiStyle.toInt == ri a 1, toString s.aiStyle.toInt, toString (ri a 1)),
    ("velocity.X", sameF s.velX (ri a 2), toString s.velX.toBits, toString (ri a 2)),
    ("velocity.Y", sameF s.velY (ri a 3), toString s.velY.toBits, toString (ri a 3)),
    ("ai[0]", sameF s.ai0 (ri a 4), toString s.ai0.toBits, toString (ri a 4)),
    ("rotation", sameF s.rotation (ri a 5), toString s.rotation.toBits, toString (ri a 5)),
    ("netUpdate", s.netUpdate == rb a 6, toString s.netUpdate, toString (rb a 6))]
  (checks.find? (fun c => !c.2.1)).map (fun c => s!"{c.1} Lean {c.2.2.1} native {c.2.2.2}")

def burn (r : Lean4Terria.UnifiedRandom) (n : Nat) : Lean4Terria.UnifiedRandom := Id.run do
  let mut r := r
  for _ in [0:n] do r := (r.nextInt).2
  return r

/-- Check one frame. -/
def checkFrame (fr : Json) (rng : Lean4Terria.UnifiedRandom) : Except String Unit := do
  let pre := arr fr "pre"
  let post := arr fr "post"
  let touched := arr fr "touched"
  unless touched.isEmpty do throw s!"native touched fields the Glowstick path must leave alone: {touched.map (·.compress)}"
  unless num fr "rawBefore" == num fr "rawAfter" do
    throw s!"native AI drew {num fr "rawAfter" - num fr "rawBefore"} random numbers; the port draws none"
  match step (stateOfRow pre) with
  | none => throw s!"step refused type {ri pre 0} aiStyle {ri pre 1}, which the corpus treats as ported"
  | some s1 =>
    if let some d := firstDiff s1 post then throw d
    let peek := (rng.next 0 1073741824).1
    unless peek == num fr "peek" do throw s!"RNG position differs: next draw Lean {peek} native {num fr "peek"}"

def checkRecord (rec : Json) (fixSum : String) : Except String Nat := do
  let i := rec.getObjValD "in"
  let out := rec.getObjValD "out"
  let thr := (rec.getObjValD "throws").compress ++ " at " ++ (rec.getObjValD "throwsAt").compress
  if out.isNull then throw s!"native threw {thr}"
  let want := (out.getObjValD "tilesChecksum").getStr?.toOption.getD ""
  unless fixSum == want do throw s!"fixture checksum Lean {fixSum} native {want}"
  let fields := (arr out "fields").map (fun j => j.getStr?.toOption.getD "")
  unless fields == expectedFields do throw s!"corpus field order {fields} differs from the driver's"
  let frames := arr out "frames"
  let kind := (i.getObjValD "kind").getStr?.toOption
  if kind == some "refuse" then
    -- a state outside the leaf's claim (other type / other aiStyle): `step` must answer `none`
    unless frames.size == 1 do throw s!"refusal record has {frames.size} frames"
    let pre := arr (frames[0]!) "pre"
    match step (stateOfRow pre) with
    | none => return 0
    | some _ => throw s!"step claims type {ri pre 0} aiStyle {ri pre 1}, which this leaf does not port"
  let mut rng := Lean4Terria.UnifiedRandom.seed (num i "seed")
  let mut consumed : Int := 0
  let mut n := 0
  for fr in frames do
    let before := num fr "rawBefore"
    unless before ≥ consumed do throw s!"frame {n}: raw draw counter went backwards ({before} < {consumed})"
    rng := burn rng (before - consumed).toNat
    match checkFrame fr rng with
    | .ok _ => pure ()
    | .error e => throw s!"frame {n}: {e}"
    consumed := num fr "rawAfter"
    n := n + 1
  if kind == some "single" then
    unless frames.size == 1 do throw s!"single case recorded {frames.size} frames"
  else
    unless frames.size == (out.getObjValD "ticks").getInt?.toOption.getD 0 do
      throw s!"trajectory recorded {frames.size} AI calls for {(out.getObjValD "ticks").compress} Update calls"
  return n

def fixtureSum (fx : Json) : Except String String := do
  let wd ← build (← Desc.ofJson? fx)
  return toString (checksum wd)

def main (args : List String) : IO UInt32 := do
  for path in args do
    let cache ← IO.mkRef (#[] : Array (String × String))
    let mut n := 0
    let mut frames := 0
    let mut trajs := 0
    let mut refusals := 0
    for line in (← corpusLines path) do
      if line.all Char.isWhitespace then continue
      let rec ← IO.ofExcept (Json.parse line)
      let fx := (rec.getObjValD "in").getObjValD "fixture"
      let key := fx.compress
      let hit := (← cache.get).find? (fun p => p.1 == key)
      let sum ← match hit with
        | some p => pure p.2
        | none => do
          let s ← IO.ofExcept (fixtureSum fx)
          cache.modify (·.push (key, s))
          pure s
      match checkRecord rec sum with
      | .ok k =>
        n := n + 1
        frames := frames + k
        let kd := ((rec.getObjValD "in").getObjValD "kind").getStr?.toOption
        if kd == some "traj" then trajs := trajs + 1
        if kd == some "refuse" then refusals := refusals + 1
      | .error e =>
        let ri := num rec "i"
        let inp := (rec.getObjValD "in").compress.take 400
        IO.eprintln s!"FIRST MISMATCH record {ri}: {e}; input {inp}"
        return 1
    IO.println s!"PASS records {n} trajectories {trajs} refusals {refusals} frames {frames}"
  return 0
