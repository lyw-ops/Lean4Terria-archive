import Lean.Data.Json
import LeafkitFixtures.World
import Lean4Terria.OriginalNpcAiStyle64

/-! Replay driver for `OriginalNpcAiStyle64`. Usage: `replay corpus.ndjson[.gz]...`.

A record is one case: `traj` (NewNPC + the original `UpdateNPC` loop) or `single` (one direct `NPC.AI()` call on an
aiStyle-64 critter). Either way `out.frames` holds one entry per original `NPC.AI()` call, recorded by Cecil hooks:
  pre / post   the modeled NPC fields before and after the call (array, order = `out.fields`)
  ctx          what the call saw outside the NPC: `Main.netMode`, `Main.dayTime`, `Main.worldSurface` bits, `maxTilesX/Y`, `maxNPCs`,
               and every active (or moved) `Main.player` / every active `Main.npc` slot with the fields the branch reads
  tc           every NPC.TargetClosest call inside the call: faceTarget, entry fields, exit fields (the callee's return values)
  light        every Lighting.AddLight request inside the call (five arguments)
  rawBefore / rawAfter / peek   Main.rand raw draw counter at entry and exit, and the next Next(2^30) from a copy of the state
  touched      names of fields the branch must not touch that changed anyway (must be empty)
Tiles come from the fixture world (rebuilt from the descriptor, checksum checked); `Main.tileSolid` from `out.solid`.
Per frame the driver feeds `pre` to the Lean `step` with Callees answered from the record, then compares every modeled field
(floats by bits, NaN = NaN), the TargetClosest inputs and count, the light requests, the untouched-fields report and the
`UnifiedRandom` position (Lean burns the draws the original's other code made between two calls, then compares the next draw). -/
open Lean LeafkitFixtures.World OriginalNpcAiStyle64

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
  #["type", "position.X", "position.Y", "velocity.X", "velocity.Y", "ai[0]", "ai[1]", "ai[3]", "localAI[0]", "localAI[1]",
    "localAI[2]", "localAI[3]", "direction", "directionY", "target", "netUpdate", "scale", "rotation", "collideX", "width", "height"]

def stateOfRow (a : Array Json) : State :=
  { type := Int32.ofInt (ri a 0), posX := rf a 1, posY := rf a 2, velX := rf a 3, velY := rf a 4, ai0 := rf a 5, ai1 := rf a 6,
    ai3 := rf a 7, localAI0 := rf a 8, localAI1 := rf a 9, localAI2 := rf a 10, localAI3 := rf a 11,
    direction := Int32.ofInt (ri a 12), directionY := Int32.ofInt (ri a 13), target := Int32.ofInt (ri a 14), netUpdate := rb a 15,
    scale := rf a 16, rotation := rf a 17, collideX := rb a 18, width := Int32.ofInt (ri a 19), height := Int32.ofInt (ri a 20) }

/-- Name of the first modeled field of `s` that differs from the recorded row. -/
def firstDiff (s : State) (a : Array Json) : Option String :=
  let fl (n : String) (x : Float32) (i : Nat) : Bool × String × String × String := (sameF x (ri a i), n, toString x.toBits, toString (ri a i))
  let it (n : String) (x : Int32) (i : Nat) : Bool × String × String × String := (x.toInt == ri a i, n, toString x.toInt, toString (ri a i))
  let bo (n : String) (x : Bool) (i : Nat) : Bool × String × String × String := (x == rb a i, n, toString x, toString (rb a i))
  let checks : Array (Bool × String × String × String) := #[
    it "type" s.type 0, fl "position.X" s.posX 1, fl "position.Y" s.posY 2, fl "velocity.X" s.velX 3, fl "velocity.Y" s.velY 4,
    fl "ai[0]" s.ai0 5, fl "ai[1]" s.ai1 6, fl "ai[3]" s.ai3 7, fl "localAI[0]" s.localAI0 8, fl "localAI[1]" s.localAI1 9,
    fl "localAI[2]" s.localAI2 10, fl "localAI[3]" s.localAI3 11, it "direction" s.direction 12, it "directionY" s.directionY 13,
    it "target" s.target 14, bo "netUpdate" s.netUpdate 15, fl "scale" s.scale 16, fl "rotation" s.rotation 17,
    bo "collideX" s.collideX 18, it "width" s.width 19, it "height" s.height 20]
  (checks.find? (fun c => !c.1)).map (fun c => s!"{c.2.1} Lean {c.2.2.1} native {c.2.2.2}")

/-- Replay state: the TargetClosest calls still to answer, the frame context, and the light requests Lean made. -/
structure RS where
  tcs : List Json
  netMode : Int32
  day : Bool
  ws : Float
  mtx : Int32
  mty : Int32
  maxNpcs : Int32
  players : Array Json
  npcs : Array Json
  world : World
  solid : Array Int
  pdw : Int32
  pdh : Int32
  lights : Array (Int32 × Int32 × Float32 × Float32 × Float32)

abbrev M := StateT RS (Except String)

def findSlot (xs : Array Json) (i : Int32) : Option (Array Json) :=
  (xs.find? (fun j => ri (j.getArr?.toOption.getD #[]) 0 == i.toInt)).map (fun j => j.getArr?.toOption.getD #[])

def calleesM : Callees M where
  netMode := do return (← get).netMode
  dayTime := do return (← get).day
  worldSurface := do return (← get).ws
  maxTiles := do let rs ← get; return (rs.mtx, rs.mty)
  maxNpcs := do return (← get).maxNpcs
  tile x y := do
    let rs ← get
    if x < 0 || y < 0 || x.toInt ≥ rs.world.w || y.toInt ≥ rs.world.h then throw s!"tile ({x},{y}) outside the fixture"
    else
      let t := rs.world.get x.toInt.toNat y.toInt.toNat
      return { nactive := t.active && !t.inActive, type := t.type, liquid := t.liquid }
  tileSolid t := do return (← get).solid.contains t.toNat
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
  player i := do
    let rs ← get
    match findSlot rs.players i with
    | some a => return { active := rb a 1, posX := rf a 2, posY := rf a 3, width := Int32.ofInt (ri a 4), height := Int32.ofInt (ri a 5) }
    | none => return { active := false, posX := 0, posY := 0, width := rs.pdw, height := rs.pdh }
  npc i := do
    let rs ← get
    match findSlot rs.npcs i with
    | some a => return { body := { active := rb a 7, posX := rf a 3, posY := rf a 4, width := Int32.ofInt (ri a 5), height := Int32.ofInt (ri a 6) },
                         damage := Int32.ofInt (ri a 1), friendly := rb a 2 }
    | none => return { body := { active := false, posX := 0, posY := 0, width := 0, height := 0 }, damage := 0, friendly := false }
  addLight i j r g b := modify fun rs => { rs with lights := rs.lights.push (i, j, r, g, b) }

def lightMatches (l : Int32 × Int32 × Float32 × Float32 × Float32) (a : Array Json) : Bool :=
  l.1.toInt == ri a 0 && l.2.1.toInt == ri a 1 && sameF l.2.2.1 (ri a 2) && sameF l.2.2.2.1 (ri a 3) && sameF l.2.2.2.2 (ri a 4)

def burn (r : Lean4Terria.UnifiedRandom) (n : Nat) : Lean4Terria.UnifiedRandom := Id.run do
  let mut r := r
  for _ in [0:n] do r := (r.nextInt).2
  return r

/-- Check one frame; returns the Lean generator after the call. -/
def checkFrame (fr : Json) (rng : Lean4Terria.UnifiedRandom) (world : World) (solid : Array Int) (pd : Int32 × Int32) :
    Except String Lean4Terria.UnifiedRandom := do
  let pre := arr fr "pre"
  let post := arr fr "post"
  let ctx := fr.getObjValD "ctx"
  let touched := arr fr "touched"
  unless touched.isEmpty do throw s!"native touched fields the aiStyle-64 branch must leave alone: {touched.map (·.compress)}"
  let rs : RS := { tcs := (arr fr "tc").toList, netMode := Int32.ofInt (num ctx "netMode"), day := (ctx.getObjValD "day").getBool?.toOption.getD false,
                   ws := Float.ofBits (num ctx "ws").toNat.toUInt64, mtx := Int32.ofInt (num ctx "mtx"), mty := Int32.ofInt (num ctx "mty"),
                   maxNpcs := Int32.ofInt (num ctx "maxNpcs"), players := arr ctx "players", npcs := arr ctx "npcs", world := world, solid := solid,
                   pdw := pd.1, pdh := pd.2, lights := #[] }
  let (res, rs') ← (step calleesM rng (stateOfRow pre)).run rs
  let (s1, rng1) := res
  if let some d := firstDiff s1 post then throw d
  unless rs'.tcs.isEmpty do throw s!"TargetClosest called {rs'.tcs.length} fewer times than the original"
  let lights := arr fr "light"
  unless rs'.lights.size == lights.size do throw s!"light requests Lean {rs'.lights.size} native {lights.size}"
  for i in [0:lights.size] do
    let a := (lights[i]!).getArr?.toOption.getD #[]
    unless lightMatches rs'.lights[i]! a do throw s!"light request {i} differs: Lean {rs'.lights[i]!.1}, native {(lights[i]!).compress}"
  let peek := (rng1.next 0 1073741824).1
  unless peek == num fr "peek" do throw s!"RNG position differs: next draw Lean {peek} native {num fr "peek"}"
  return rng1

def checkRecord (rec : Json) (world : World) (fixSum : String) : Except String (Nat × Nat) := do
  let i := rec.getObjValD "in"
  let out := rec.getObjValD "out"
  let thr := (rec.getObjValD "throws").compress ++ " at " ++ (rec.getObjValD "throwsAt").compress
  if out.isNull then throw s!"native threw {thr}"
  let want := (out.getObjValD "tilesChecksum").getStr?.toOption.getD ""
  unless fixSum == want do throw s!"fixture checksum Lean {fixSum} native {want}"
  let fields := (arr out "fields").map (fun j => j.getStr?.toOption.getD "")
  unless fields == expectedFields do throw s!"corpus field order {fields} differs from the driver's"
  let solid := (arr out "solid").map (fun j => j.getInt?.toOption.getD (-1))
  let pdA := arr out "playerDefault"
  let pd : Int32 × Int32 := (Int32.ofInt (ri pdA 0), Int32.ofInt (ri pdA 1))
  let frames := arr out "frames"
  let mut rng := Lean4Terria.UnifiedRandom.seed (num i "seed")
  let mut consumed : Int := 0
  let mut n := 0
  for fr in frames do
    let before := num fr "rawBefore"
    unless before ≥ consumed do throw s!"frame {n}: raw draw counter went backwards ({before} < {consumed})"
    rng := burn rng (before - consumed).toNat
    match checkFrame fr rng world solid pd with
    | .ok r => rng := r
    | .error e => throw s!"frame {n}: {e}"
    consumed := num fr "rawAfter"
    n := n + 1
  unless frames.size == (out.getObjValD "ticks").getInt?.toOption.getD 0 || (i.getObjValD "kind").getStr?.toOption == some "traj" do
    throw s!"single case recorded {frames.size} frames"
  return (1, n)

def main (args : List String) : IO UInt32 := do
  for path in args do
    let cache ← IO.mkRef (#[] : Array (String × World × String))
    let mut n := 0
    let mut frames := 0
    let mut trajs := 0
    for line in (← corpusLines path) do
      if line.all Char.isWhitespace then continue
      let rec ← IO.ofExcept (Json.parse line)
      let fx := (rec.getObjValD "in").getObjValD "fixture"
      let key := fx.compress
      let hit := (← cache.get).find? (fun p => p.1 == key)
      let (wd, sum) ← match hit with
        | some p => pure (p.2.1, p.2.2)
        | none => do
          let wd ← IO.ofExcept (build (← IO.ofExcept (Desc.ofJson? fx)))
          let s := toString (checksum wd)
          cache.modify (·.push (key, wd, s))
          pure (wd, s)
      match checkRecord rec wd sum with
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
