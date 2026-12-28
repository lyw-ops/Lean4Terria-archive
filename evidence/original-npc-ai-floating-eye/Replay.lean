import Lean.Data.Json
import LeafkitFixtures.World
import Lean4Terria.OriginalNpcAiFloatingEye

/-! Replay driver for `OriginalNpcAiFloatingEye`. Usage: `replay corpus.ndjson[.gz]...`.

A record is one case: `traj` (NewNPC + the original `UpdateNPC` loop) or `single` (one direct `AI_002_FloatingEye` call).
Either way `out.frames` holds one entry per original `AI_002_FloatingEye` call, recorded by Cecil hooks:
  pre / post   the modeled NPC fields before and after the call (array, order = `out.fields`)
  ctx          Main.IsItDay(), Main.worldSurface bits and Player.ZoneGraveyard of the target, as the call saw them
  tc           every NPC.TargetClosest call inside the call: faceTarget, entry fields, exit fields (the callee's return values)
  dust         every Dust.NewDust request inside the call (nine arguments)
  rawBefore / rawAfter / peek   Main.rand raw draw counter at entry and exit, and the next Next(2^30) from a copy of the state
  touched      names of fields the Demon Eye path must not touch that changed anyway (must be empty)
Per frame the driver feeds `pre` to the Lean `step` with Callees answered from the record, then compares every modeled field
(floats by bits, NaN = NaN), the TargetClosest inputs and count, the dust requests, the untouched-fields report and the
`UnifiedRandom` position (Lean burns the draws the original's other code made between two calls, then compares the next draw). -/
open Lean LeafkitFixtures.World OriginalNpcAiFloatingEye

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
  #["type", "position.X", "position.Y", "velocity.X", "velocity.Y", "oldVelocity.X", "oldVelocity.Y", "netOffset.X", "netOffset.Y",
    "direction", "directionY", "target", "timeLeft", "noGravity", "noTileCollide", "collideX", "collideY", "wet", "netUpdate",
    "despawnEncouraged", "scale", "width", "height"]

def stateOfRow (a : Array Json) : State :=
  { type := Int32.ofInt (ri a 0), posX := rf a 1, posY := rf a 2, velX := rf a 3, velY := rf a 4, oldVelX := rf a 5,
    oldVelY := rf a 6, netOffsetX := rf a 7, netOffsetY := rf a 8, direction := Int32.ofInt (ri a 9),
    directionY := Int32.ofInt (ri a 10), target := Int32.ofInt (ri a 11), timeLeft := Int32.ofInt (ri a 12),
    noGravity := rb a 13, noTileCollide := rb a 14, collideX := rb a 15, collideY := rb a 16, wet := rb a 17,
    netUpdate := rb a 18, despawnEncouraged := rb a 19, scale := rf a 20, width := Int32.ofInt (ri a 21),
    height := Int32.ofInt (ri a 22) }

/-- Name of the first modeled field of `s` that differs from the recorded row. -/
def firstDiff (s : State) (a : Array Json) : Option String :=
  let checks : Array (String × Bool × String × String) := #[
    ("type", s.type.toInt == ri a 0, toString s.type.toInt, toString (ri a 0)),
    ("position.X", sameF s.posX (ri a 1), toString s.posX.toBits, toString (ri a 1)),
    ("position.Y", sameF s.posY (ri a 2), toString s.posY.toBits, toString (ri a 2)),
    ("velocity.X", sameF s.velX (ri a 3), toString s.velX.toBits, toString (ri a 3)),
    ("velocity.Y", sameF s.velY (ri a 4), toString s.velY.toBits, toString (ri a 4)),
    ("oldVelocity.X", sameF s.oldVelX (ri a 5), toString s.oldVelX.toBits, toString (ri a 5)),
    ("oldVelocity.Y", sameF s.oldVelY (ri a 6), toString s.oldVelY.toBits, toString (ri a 6)),
    ("netOffset.X", sameF s.netOffsetX (ri a 7), toString s.netOffsetX.toBits, toString (ri a 7)),
    ("netOffset.Y", sameF s.netOffsetY (ri a 8), toString s.netOffsetY.toBits, toString (ri a 8)),
    ("direction", s.direction.toInt == ri a 9, toString s.direction.toInt, toString (ri a 9)),
    ("directionY", s.directionY.toInt == ri a 10, toString s.directionY.toInt, toString (ri a 10)),
    ("target", s.target.toInt == ri a 11, toString s.target.toInt, toString (ri a 11)),
    ("timeLeft", s.timeLeft.toInt == ri a 12, toString s.timeLeft.toInt, toString (ri a 12)),
    ("noGravity", s.noGravity == rb a 13, toString s.noGravity, toString (rb a 13)),
    ("noTileCollide", s.noTileCollide == rb a 14, toString s.noTileCollide, toString (rb a 14)),
    ("collideX", s.collideX == rb a 15, toString s.collideX, toString (rb a 15)),
    ("collideY", s.collideY == rb a 16, toString s.collideY, toString (rb a 16)),
    ("wet", s.wet == rb a 17, toString s.wet, toString (rb a 17)),
    ("netUpdate", s.netUpdate == rb a 18, toString s.netUpdate, toString (rb a 18)),
    ("despawnEncouraged", s.despawnEncouraged == rb a 19, toString s.despawnEncouraged, toString (rb a 19)),
    ("scale", sameF s.scale (ri a 20), toString s.scale.toBits, toString (ri a 20)),
    ("width", s.width.toInt == ri a 21, toString s.width.toInt, toString (ri a 21)),
    ("height", s.height.toInt == ri a 22, toString s.height.toInt, toString (ri a 22))]
  (checks.find? (fun c => !c.2.1)).map (fun c => s!"{c.1} Lean {c.2.2.1} native {c.2.2.2}")

/-- Replay state: the TargetClosest calls still to answer, the frame context, and the dust requests Lean made. -/
structure RS where
  tcs : List Json
  day : Bool
  ws : Float
  grave : Bool
  preTarget : Int
  dust : Array DustRequest

abbrev M := StateT RS (Except String)

def calleesM : Callees M where
  targetClosest face s := do
    let rs ← get
    match rs.tcs with
    | [] => throw "TargetClosest called more often than the original did"
    | t :: rest =>
      let pre := arr t "pre"
      let post := arr t "post"
      let nf := (t.getObjValD "face").getBool?.toOption.getD false
      unless nf == face do throw s!"TargetClosest faceTarget Lean {face} native {nf}"
      unless s.target.toInt == ri pre 0 && s.direction.toInt == ri pre 1 && s.directionY.toInt == ri pre 2 &&
          s.netUpdate == rb pre 3 && sameF s.posX (ri pre 4) && sameF s.posY (ri pre 5) && s.width.toInt == ri pre 6 &&
          s.height.toInt == ri pre 7 do
        throw s!"TargetClosest called with a different NPC state: Lean target {s.target.toInt} dir {s.direction.toInt} dirY {s.directionY.toInt} netUpdate {s.netUpdate} posBits {s.posX.toBits},{s.posY.toBits}; native {pre.map (·.compress)}"
      set { rs with tcs := rest }
      return { s with target := Int32.ofInt (ri post 0), direction := Int32.ofInt (ri post 1),
                      directionY := Int32.ofInt (ri post 2), netUpdate := rb post 3 }
  isItDay := do return (← get).day
  worldSurface := do return (← get).ws
  zoneGraveyard t := do
    let rs ← get
    unless t.toInt == rs.preTarget do throw s!"ZoneGraveyard asked for target {t.toInt}, native read {rs.preTarget}"
    return rs.grave
  newDust r := modify fun rs => { rs with dust := rs.dust.push r }

def dustMatches (d : DustRequest) (a : Array Json) : Bool :=
  sameF d.x (ri a 0) && sameF d.y (ri a 1) && d.width.toInt == ri a 2 && d.height.toInt == ri a 3 && d.kind.toInt == ri a 4 &&
  sameF d.speedX (ri a 5) && sameF d.speedY (ri a 6) && d.alpha.toInt == ri a 7 && d.color.toNat == (ri a 8).toNat &&
  sameF d.scale (ri a 9)

def burn (r : Lean4Terria.UnifiedRandom) (n : Nat) : Lean4Terria.UnifiedRandom := Id.run do
  let mut r := r
  for _ in [0:n] do r := (r.nextInt).2
  return r

/-- Check one frame; returns the Lean generator after the call. -/
def checkFrame (fr : Json) (rng : Lean4Terria.UnifiedRandom) : Except String Lean4Terria.UnifiedRandom := do
  let pre := arr fr "pre"
  let post := arr fr "post"
  let ctx := fr.getObjValD "ctx"
  let touched := arr fr "touched"
  unless touched.isEmpty do throw s!"native touched fields the Demon Eye path must leave alone: {touched.map (·.compress)}"
  let rs : RS := { tcs := (arr fr "tc").toList, day := (ctx.getObjValD "day").getBool?.toOption.getD false,
                   ws := Float.ofBits (num ctx "ws").toNat.toUInt64, grave := (ctx.getObjValD "grave").getBool?.toOption.getD false,
                   preTarget := ri pre 11, dust := #[] }
  let (res, rs') ← (step calleesM rng (stateOfRow pre)).run rs
  match res with
  | none => throw s!"step refused type {ri pre 0}, which the corpus treats as ported"
  | some (s1, rng1) =>
    if let some d := firstDiff s1 post then throw d
    unless rs'.tcs.isEmpty do throw s!"TargetClosest called {rs'.tcs.length} fewer times than the original"
    let dust := arr fr "dust"
    unless rs'.dust.size == dust.size do throw s!"dust requests Lean {rs'.dust.size} native {dust.size}"
    for i in [0:dust.size] do
      let a := (dust[i]!).getArr?.toOption.getD #[]
      unless dustMatches rs'.dust[i]! a do throw s!"dust request {i} differs: Lean {repr rs'.dust[i]!} native {(dust[i]!).compress}"
    let peek := (rng1.next 0 1073741824).1
    unless peek == num fr "peek" do throw s!"RNG position differs: next draw Lean {peek} native {num fr "peek"}"
    return rng1

def checkRecord (rec : Json) (fixSum : String) : Except String (Nat × Nat) := do
  let i := rec.getObjValD "in"
  let out := rec.getObjValD "out"
  let thr := (rec.getObjValD "throws").compress ++ " at " ++ (rec.getObjValD "throwsAt").compress
  if out.isNull then throw s!"native threw {thr}"
  let want := (out.getObjValD "tilesChecksum").getStr?.toOption.getD ""
  unless fixSum == want do throw s!"fixture checksum Lean {fixSum} native {want}"
  let fields := (arr out "fields").map (fun j => j.getStr?.toOption.getD "")
  unless fields == expectedFields do throw s!"corpus field order {fields} differs from the driver's"
  let frames := arr out "frames"
  let mut rng := Lean4Terria.UnifiedRandom.seed (num i "seed")
  let mut consumed : Int := 0
  let mut n := 0
  for fr in frames do
    let before := num fr "rawBefore"
    unless before ≥ consumed do throw s!"frame {n}: raw draw counter went backwards ({before} < {consumed})"
    rng := burn rng (before - consumed).toNat
    match checkFrame fr rng with
    | .ok r => rng := r
    | .error e => throw s!"frame {n}: {e}"
    consumed := num fr "rawAfter"
    n := n + 1
  unless frames.size == (out.getObjValD "ticks").getInt?.toOption.getD 0 || (i.getObjValD "kind").getStr?.toOption == some "traj" do
    throw s!"single case recorded {frames.size} frames"
  return (1, n)

def fixtureSum (fx : Json) : Except String String := do
  let wd ← build (← Desc.ofJson? fx)
  return toString (checksum wd)

def main (args : List String) : IO UInt32 := do
  for path in args do
    let cache ← IO.mkRef (#[] : Array (String × String))
    let mut n := 0
    let mut frames := 0
    let mut trajs := 0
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
      | .ok (_, k) =>
        n := n + 1
        frames := frames + k
        if ((rec.getObjValD "in").getObjValD "kind").getStr?.toOption == some "traj" then trajs := trajs + 1
      | .error e =>
        let ri := num rec "i"
        let inp := (rec.getObjValD "in").compress.take 400
        IO.eprintln s!"FIRST MISMATCH record {ri}: {e}; input {inp}"
        return 1
    IO.println s!"PASS records {n} trajectories {trajs} frames {frames}"
  return 0
