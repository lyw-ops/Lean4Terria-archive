import Lean4Terria.OriginalGreenSlime
import Lean4Terria.OriginalTileRules
import Std.Data.HashMap

/-!
Frame-by-frame replay of the vanilla Green Slime captures in `../cases/*.txt`.

For each case: seed `Rng` from `seed`, build the arena grid from the `tile` lines (air elsewhere),
spawn the slime with `OriginalGreenSlime.spawn` at `spawn x y`, compare frame 0 with `expect 0`,
then for each frame apply the `player` and `event` inputs, run `OriginalGreenSlime.update` and
compare every field of `expect k`. Frames after a path the port does not transcribe are counted as
`unsupported` and not compared.

usage: lean --run Replay.lean [--quiet] CASE.txt ...
-/

open Lean4Terria
open Lean4Terria.OriginalGreenSlime
open Lean4Terria.OriginalCollision (Grid Vector)
open Lean4Terria.OriginalWorld (Tile TileShape)

def f32 (bits : Nat) : Float32 := Float32.ofBits (UInt32.ofNat bits)
def b32 (x : Float32) : String := toString x.toBits.toNat
def flag (b : Bool) : String := if b then "1" else "0"
def int (s : String) : Int := s.toInt?.getD 0
def nat (s : String) : Nat := s.toNat?.getD 0

def showDouble (x : Float) : String :=
  if x == x.floor && x.abs < 1e15 then s!"{x.toInt64.toInt}.0" else toString x

/-- The fields compared with the original, in the capture's own spelling. -/
def fields (n : Slime) (gravity : Float32) (nearby : Float32) (rng : Rng) : List (String × String) :=
  let v (p : Vector) := s!"{b32 p.x},{b32 p.y}"
  let (rx, ry, rw, rh) := n.targetRect
  [("active", flag n.active), ("type", "1"), ("netID", "-3"), ("aiStyle", "1"), ("life", toString n.life),
   ("lifeMax", toString n.lifeMax), ("damage", toString n.damage), ("defense", toString n.defense),
   ("width", toString n.width), ("height", toString n.height), ("scale", b32 n.scale),
   ("knockBackResist", b32 n.knockBackResist), ("value", b32 n.value), ("alpha", toString n.alpha),
   ("npcSlots", b32 n.npcSlots), ("position", v n.position), ("velocity", v n.velocity),
   ("oldPosition", v n.oldPosition), ("oldVelocity", v n.oldVelocity), ("direction", toString n.direction),
   ("directionY", toString n.directionY), ("oldDirection", toString n.oldDirection),
   ("oldDirectionY", toString n.oldDirectionY), ("spriteDirection", toString n.spriteDirection),
   ("target", toString n.target), ("oldTarget", toString n.oldTarget), ("aiAction", toString n.aiAction),
   ("collideX", flag n.collideX), ("collideY", flag n.collideY), ("wet", flag n.wet), ("wetCount", "0"),
   ("lavaWet", "0"), ("honeyWet", "0"), ("shimmerWet", "0"), ("timeLeft", toString n.timeLeft),
   ("justHit", flag n.justHit), ("netUpdate", flag n.netUpdate), ("gfxOffY", b32 n.gfxOffY),
   ("stepSpeed", b32 n.stepSpeed), ("stairFall", flag n.stairFall), ("rotation", b32 n.rotation),
   ("soundDelay", toString n.soundDelay), ("noGravity", "0"), ("noTileCollide", "0"), ("lavaImmune", "0"),
   ("friendly", "0"), ("townNPC", "0"), ("boss", "0"), ("confused", "0"), ("extraValue", "0"),
   ("defDefense", toString n.defDefense), ("defDamage", toString n.defDamage), ("defLifeMax", "14"),
   ("whoAmI", "0"), ("despawnEncouraged", flag n.despawnEncouraged),
   ("ai0", b32 n.ai0), ("ai1", b32 n.ai1), ("ai2", b32 n.ai2), ("ai3", b32 n.ai3),
   ("localAI0", "0"), ("localAI1", "0"), ("localAI2", "0"), ("localAI3", "0"),
   ("immune255", toString n.immune[255]!), ("immune1", toString n.immune[1]!),
   ("frame.Y", toString n.frameY), ("frame.Height", "0"), ("frame.Width", "0"),
   ("netOffset.X", "0"), ("netOffset.Y", "0"),
   ("targetRect.X", toString rx), ("targetRect.Y", toString ry), ("targetRect.Width", toString rw),
   ("targetRect.Height", toString rh), ("frameCounter", showDouble n.frameCounter),
   ("color", s!"{n.color.r},{n.color.g},{n.color.b},{n.color.a}"), ("NPC.gravity", b32 gravity),
   ("player.nearbyActiveNPCs", b32 nearby),
   ("rng", ",".intercalate ((List.range 55).map fun i => toString rng.table[i + 1]!.toInt))]

def parseExpect (words : List String) : List (String × String) :=
  words.filterMap fun w => match w.splitOn "=" with
    | [k, v] => some (k, v)
    | _ => none

structure Totals where
  cases : Nat := 0
  frames : Nat := 0
  values : Nat := 0
  badFrames : Nat := 0
  badValues : Nat := 0
  unsupported : Nat := 0
  byField : List (String × Nat) := []
  /-- Branch counters evaluated on the state before each compared update. -/
  branches : List (String × Nat) := []

def bump (xs : List (String × Nat)) (k : String) : List (String × Nat) :=
  if xs.any (·.1 == k) then xs.map fun (a, n) => if a == k then (a, n + 1) else (a, n) else xs ++ [(k, 1)]

def tileOf (ws : Array String) : Nat × Nat × Tile :=
  let shape : TileShape := match nat ws[4]! with
    | 0 => .full | 1 => .halfBlock | s => .slope (UInt8.ofNat (s - 1))
  let tile : Tile :=
    { id := some (UInt16.ofNat (nat ws[3]!)), shape := shape, actuated := (nat ws[5]! != 0),
      frame := some (int ws[6]!, int ws[7]!), tilePaint := UInt8.ofNat (nat ws[8]!) }
  (nat ws[1]!, nat ws[2]!, tile)

def runCase (path : System.FilePath) (quiet : Bool) (t : Totals) : IO Totals := do
  let lines := (← IO.FS.lines path).filter (fun l => !l.startsWith "#" && !l.isEmpty)
  let mut t := { t with cases := t.cases + 1 }
  let mut name := path.toString
  let mut seed : Int := 0
  let mut worldWords : Array String := #[]
  let mut tiles : Std.HashMap (Nat × Nat) Tile := {}
  let mut seedTable : String := ""
  -- header
  for l in lines do
    let ws := (l.splitOn " ").toArray
    match ws[0]! with
    | "case" => name := ws[1]!
    | "seed" => seed := int ws[1]!
    | "world" => worldWords := ws
    | "seedtable" => seedTable := ws[1]!
    | "tile" => let (x, y, tile) := tileOf ws; tiles := tiles.insert (x, y) tile
    | _ => pure ()
  let w := worldWords
  let grid : Grid := { width := nat w[5]!, height := nat w[6]!, tileAt := fun x y => tiles.getD (x, y) default,
                       rules := OriginalTileRules.collision }
  let world : World :=
    { grid := grid, dayTime := (nat w[1]! != 0), slimeRain := (nat w[2]! != 0),
      worldSurface := Float.ofBits (UInt64.ofNat (nat w[3]!)), rockLayer := Float.ofBits (UInt64.ofNat (nat w[4]!)),
      activeRangeX := int w[7]!, activeRangeY := int w[8]!, activeTime := int w[9]!, screenWidth := int w[10]!,
      screenHeight := int w[11]!, frameHeight := int w[12]!, frameCount := int w[13]! }
  let mut rng := Rng.seed seed
  let ownSeed := ",".intercalate ((List.range 55).map fun i => toString rng.table[i + 1]!.toInt)
  if ownSeed != seedTable then IO.println s!"{name}: seeded table differs from the original"
  let mut slime : Slime := default
  let mut nearby : Float32 := 0
  let mut gravity : Float32 := 0
  let mut players : Array Player := #[]
  let mut stopped : Option String := none
  let mut shown := 0
  let mut caseBad := 0
  let mut caseFrames := 0
  for l in lines do
    let ws := (l.splitOn " ").toArray
    match ws[0]! with
    | "spawn" => slime := spawn world (int ws[1]!) (int ws[2]!)
    | "player" =>
      let p : Player :=
        { index := nat ws[2]!, active := (nat ws[3]! != 0), dead := (nat ws[4]! != 0), ghost := (nat ws[5]! != 0),
          position := ⟨f32 (nat ws[6]!), f32 (nat ws[7]!)⟩, width := nat ws[8]!, height := nat ws[9]!,
          aggro := int ws[10]!, itemAnimation := int ws[11]!, noAggro := (nat ws[12]! != 0) }
      players := #[p]
    | "event" =>
      match ws[2]! with
      | "life" => slime := { slime with life := int ws[3]! }
      | "justHit" => slime := { slime with justHit := (nat ws[3]! != 0) }
      | "velocity" => slime := { slime with velocity := ⟨f32 (nat ws[3]!), f32 (nat ws[4]!)⟩ }
      | other => throw <| IO.userError s!"unknown event {other}"
    | "expect" =>
      let k := nat ws[1]!
      let expected := parseExpect (ws.toList.drop 2)
      if k == 0 then
        nearby := f32 (nat ((expected.lookup "player.nearbyActiveNPCs").getD "0"))
        gravity := f32 (nat ((expected.lookup "NPC.gravity").getD "0"))
      else
        if stopped.isSome then
          t := { t with unsupported := t.unsupported + 1 }
          continue
        -- branch counters (conditions of AI_001_Slimes read on the state the update starts from)
        let pre := slime
        let ground := pre.active && pre.velocity.y == 0
        let embedded := pre.collideY && pre.oldVelocity.y != 0 &&
          OriginalGreenSlime.solidCollision grid pre.position pre.width pre.height
        let steering := pre.active && !ground && pre.target < 255 &&
          ((pre.direction == 1 && pre.velocity.x < 3) || (pre.direction == -1 && pre.velocity.x > -3))
        for (key, cond) in [("ground: embedded after landing, x -= vx + dir", ground && embedded),
                            ("ground: landed where the long jump began (turn)", ground && pre.ai3 != 0 && pre.ai3 == pre.position.x && !embedded),
                            ("air: steering branch", steering),
                            ("air: wall push-back (collideX, |vx| = 0.2)", steering && pre.collideX && pre.velocity.x.abs == 0.2),
                            ("air: embedded, x -= vx + dir", steering && embedded),
                            ("air: drag 0.93 (moving against direction)", steering &&
                               !((pre.direction == -1 && pre.velocity.x.toFloat < 0.01) || (pre.direction == 1 && pre.velocity.x.toFloat > -0.01)))] do
          if cond then t := { t with branches := bump t.branches key }
        let step := update world players rng slime
        if let some why := step.unsupported then
          stopped := some why
          t := { t with unsupported := t.unsupported + 1 }
          if !quiet then IO.println s!"{name}: frame {k}: unsupported path ({why}); later frames not compared"
          continue
        slime := step.slime
        rng := step.rng
        if let some g := step.gravity then gravity := g
        for (_, d) in step.nearby do nearby := nearby + d
      let actual := fields slime gravity nearby rng
      t := { t with frames := t.frames + 1 }
      caseFrames := caseFrames + 1
      let mut bad : List String := []
      for (key, value) in expected do
        t := { t with values := t.values + 1 }
        match actual.lookup key with
        | some mine => if mine != value then bad := bad ++ [s!"{key}: original {value} lean {mine}"]
        | none => bad := bad ++ [s!"{key}: not produced"]
      if !bad.isEmpty then
        t := { t with badFrames := t.badFrames + 1, badValues := t.badValues + bad.length }
        caseBad := caseBad + 1
        for b in bad do t := { t with byField := bump t.byField ((b.splitOn ":")[0]!) }
        if shown < 3 && !quiet then
          shown := shown + 1
          IO.println s!"{name}: frame {k}: {bad.length} differing values"
          for b in bad.take 6 do IO.println s!"    {b.take 160}"
    | _ => pure ()
  IO.println s!"{name}: {caseFrames} frames compared, {caseFrames - caseBad} identical{match stopped with | some why => s!", stopped at an unsupported path: {why}" | none => ""}"
  return t

def main (args : List String) : IO UInt32 := do
  let quiet := args.contains "--quiet"
  let files := args.filter (· != "--quiet")
  let mut t : Totals := {}
  for f in files do t ← runCase f quiet t
  IO.println s!"TOTAL cases {t.cases}, frames {t.frames} (incl. frame 0), values {t.values}, frames with differences {t.badFrames}, differing values {t.badValues}, frames not compared (unsupported) {t.unsupported}"
  if !t.byField.isEmpty then IO.println s!"differences by field: {t.byField}"
  for (k, n) in t.branches do IO.println s!"branch count  {n}  {k}"
  return if t.badFrames == 0 then 0 else 1
