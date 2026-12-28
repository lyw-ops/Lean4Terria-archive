import Lean4Terria.OriginalAccessoryMovement
import Lean4Terria.OriginalPlayerActions
import Std.Data.HashMap

/-! Replay of a TrajProbe corpus (shipped Mono, the REAL `Player.Update(0)` per frame, unpatched) against
`OriginalAccessoryMovement.frame`. Every frame compares position / velocity (bits), jump, direction, dash timers,
fallStart, slideDir, the stats the slice writes, the static jumpHeight / jumpSpeed and every flag.
Usage: `ReplayTraj CORPUS [MAX_FAILURE_LINES]`. -/

open Lean4Terria.OriginalAccessoryMovement
open Lean4Terria.OriginalCollision (Vector Grid TileRules)

def hexNat (s : String) : Nat :=
  s.foldl (fun acc c =>
    let d := if c.isDigit then c.toNat - '0'.toNat else if 'A' ≤ c ∧ c ≤ 'F' then c.toNat - 'A'.toNat + 10
      else c.toNat - 'a'.toNat + 10
    acc * 16 + d) 0
def f32h (s : String) : Float32 := Float32.ofBits (hexNat s).toUInt32
def strip (s : String) : String :=
  String.ofList ((s.toList.dropWhile (·.isWhitespace)).reverse.dropWhile (·.isWhitespace)).reverse
def int (s : String) : Int := s.toInt?.getD (-999999999)
def hex32 (f : Float32) : String :=
  let s := String.ofList (Nat.toDigits 16 f.toBits.toNat) |>.toUpper
  String.ofList (List.replicate (8 - s.length) '0') ++ s
def words (s : String) : Array String := ((s.splitOn " ").filter (· ≠ "")).toArray
def bit (s : String) (i : Nat) : Bool := (s.toList.getD i '0') == '1'
def bs (b : Bool) : String := if b then "1" else "0"

structure Native where
  pos : Array String
  ints : Array String
  floats : Array String
  bools : String

def parseState (parts : Array String) (k : Nat) : Native :=
  { pos := words (parts.getD k ""), ints := words (parts.getD (k + 1) ""), floats := words (parts.getD (k + 2) ""),
    bools := strip (parts.getD (k + 3) "") }

def kindsOf (b : String) (o : Nat) : JumpKinds :=
  { cloud := bit b o, sandstorm := bit b (o + 1), blizzard := bit b (o + 2), fart := bit b (o + 3), sail := bit b (o + 4) }
def kindsStr (j : JumpKinds) : String := String.join ([j.cloud, j.sandstorm, j.blizzard, j.fart, j.sail].map bs)

/-- The initial player from the case header (fields the probe recorded; the rest are the Player defaults). -/
def mkPlayer (n : Native) : Player :=
  let i (k : Nat) := int (n.ints.getD k "0")
  let f (k : Nat) := f32h (n.floats.getD k "0")
  let b := n.bools
  let body : Lean4Terria.OriginalPlayerCollision.Body := {
    position := ⟨f32h n.pos[0]!, f32h n.pos[1]!⟩, velocity := ⟨f32h n.pos[2]!, f32h n.pos[3]!⟩,
    jump := i 0, fallStart := i 7, gfxOffY := f 7, stepSpeed := f 9, gravity := f 0 }
  { body, direction := i 1, dash := i 2, dashDelay := i 3, dashTime := i 4, eocDash := i 5, eocHit := i 6,
    slideDir := i 8, spikedBoots := i 10, dashType := i 11, extraFall := i 12, jumpHeight := i 14,
    miscCounter := int (n.ints.getD 15 "0"),
    maxFallSpeed := f 1, runAcceleration := f 2, maxRunSpeed := f 3, accRunSpeed := f 4, runSlowdown := f 5,
    moveSpeed := f 6, jumpSpeedBoost := f 8, jumpSpeed := f 10,
    releaseJump := bit b 0, releaseLeft := bit b 1, releaseRight := bit b 2, releaseDash := bit b 3, sliding := bit b 4,
    autoJump := bit b 5, sandStorm := bit b 6, justJumped := bit b 7, jumpBoost := bit b 8, noFallDmg := bit b 9,
    onWrongGround := bit b 12, canJumpAgain := kindsOf b 13, performing := kindsOf b 18, has := kindsOf b 23 }

/-- The Lean state in the probe's field order (statLife, immune, dead, immuneTime are compared separately). -/
def leanState (p : Player) : Array String × Array String × Array String × String :=
  let b := p.body
  (#[hex32 b.position.x, hex32 b.position.y, hex32 b.velocity.x, hex32 b.velocity.y],
   #[toString b.jump, toString p.direction, toString p.dash, toString p.dashDelay, toString p.dashTime,
     toString p.eocDash, toString p.eocHit, toString b.fallStart, toString p.slideDir, "life", toString p.spikedBoots,
     toString p.dashType, toString p.extraFall, "immuneTime", toString p.jumpHeight, toString p.miscCounter],
   #[hex32 b.gravity, hex32 p.maxFallSpeed, hex32 p.runAcceleration, hex32 p.maxRunSpeed, hex32 p.accRunSpeed,
     hex32 p.runSlowdown, hex32 p.moveSpeed, hex32 b.gfxOffY, hex32 p.jumpSpeedBoost, hex32 b.stepSpeed, hex32 p.jumpSpeed],
   String.join ([p.releaseJump, p.releaseLeft, p.releaseRight, p.releaseDash, p.sliding, p.autoJump, p.sandStorm,
     p.justJumped, p.jumpBoost, p.noFallDmg].map bs) ++ "??" ++ bs p.onWrongGround ++ kindsStr p.canJumpAgain ++
     kindsStr p.performing ++ kindsStr p.has)

def intNames : Array String := #["jump", "direction", "dash", "dashDelay", "dashTime", "eocDash", "eocHit", "fallStart",
  "slideDir", "statLife", "spikedBoots", "dashType", "extraFall", "immuneTime", "jumpHeight", "miscCounter"]
def floatNames : Array String := #["gravity", "maxFallSpeed", "runAcceleration", "maxRunSpeed", "accRunSpeed",
  "runSlowdown", "moveSpeed", "gfxOffY", "jumpSpeedBoost", "stepSpeed", "jumpSpeed"]
def boolNames : Array String := #["releaseJump", "releaseLeft", "releaseRight", "releaseDash", "sliding", "autoJump",
  "sandStorm", "justJumped", "jumpBoost", "noFallDmg", "immune", "dead", "onWrongGround", "cja.cloud", "cja.sandstorm",
  "cja.blizzard", "cja.fart", "cja.sail", "perf.cloud", "perf.sandstorm", "perf.blizzard", "perf.fart", "perf.sail",
  "has.cloud", "has.sandstorm", "has.blizzard", "has.fart", "has.sail"]

def diff (n : Native) (p : Player) : Array String := Id.run do
  let (pos, ints, floats, bools) := leanState p
  let mut d : Array String := #[]
  for k in [:4] do
    if pos[k]! != n.pos.getD k "?" then d := d.push s!"{#["pos.x", "pos.y", "vel.x", "vel.y"][k]!} lean {pos[k]!} native {n.pos.getD k "?"}"
  for k in [:ints.size] do
    if ints[k]! != "life" && ints[k]! != "immuneTime" && (k < 15 || n.ints.size > 15) && ints[k]! != n.ints.getD k "?" then
      d := d.push s!"{intNames[k]!} lean {ints[k]!} native {n.ints.getD k "?"}"
  for k in [:floats.size] do
    if floats[k]! != n.floats.getD k "?" then d := d.push s!"{floatNames[k]!} lean {floats[k]!} native {n.floats.getD k "?"}"
  for k in [:boolNames.size] do
    let l := (bools.toList.getD k '?')
    if l != '?' && l != (n.bools.toList.getD k '!') then d := d.push s!"{boolNames[k]!} lean {l} native {n.bools.toList.getD k '!'}"
  return d

def main (args : List String) : IO UInt32 := do
  let lines ← IO.FS.lines args.head!
  let maxShow := (args.getD 1 "10").toNat!
  -- world from the header
  let mut blocks : Array (Int × Int × Int × Int) := #[]
  let mut doubleTap := true
  let mut surface : Float := 300.0
  for line in lines do
    if line.startsWith "H world" then
      for b in (words line).extract 2 1000 do
        match (b.splitOn ",").map int with
        | [a, c, d, e] => blocks := blocks.push (a, c, d, e)
        | _ => pure ()
    if line.startsWith "H env" then
      doubleTap := (words line).contains "DashControl=AllowDoubleTap"
      for wd in words line do
        if wd.startsWith "worldSurface=" then surface := ((wd.drop 13).toString.toNat?.getD 300).toFloat
  let solid (x y : Int) : Bool := blocks.any fun (x0, y0, x1, y1) => x0 ≤ x && x ≤ x1 && y0 ≤ y && y ≤ y1
  let dirt : Lean4Terria.OriginalWorld.Tile := { id := some 0 }
  let grid : Grid := { width := 200, height := 600,
                       tileAt := fun x y => if solid x y then dirt else default,
                       rules := fun id => if id == 0 then { solid := true } else {} }
  let world : World := { grid, maxTilesX := 200, worldSurface := surface, solid, rightWorld := 3200,
                         tileAt := fun x y => if x < 0 || y < 0 || x ≥ 200 || y ≥ 600 then none
                                              else some (if solid x y then dirt else default),
                         doubleTapDash := doubleTap }
  let mut cur : Option (String × Player × Array Nat × Int) := none   -- id, player, items, native life
  let mut frames := 0
  let mut cases := 0
  let mut failed := 0
  let mut oos : Std.HashMap String Nat := {}
  let mut lifeChecks := 0
  let mut lifeBad := 0
  let mut nativeErr := 0
  let mut shown := 0
  let mut dead := false
  let mut cov : Std.HashMap String Nat := {}
  for line in lines do
    let parts := (line.splitOn " | ").toArray
    if line.startsWith "C " then
      cases := cases + 1
      let n := parseState parts 2
      let items := ((parts.getD 1 "").splitOn ",").filter (· ≠ "") |>.map String.toNat! |>.toArray
      cur := some ((words line).getD 1 "", mkPlayer n, items, int (n.ints.getD 9 "100"))
      dead := false
      continue
    if line.startsWith "E " then nativeErr := nativeErr + 1; IO.println s!"NATIVE {line}"; continue
    if line.startsWith "S " then
      -- the probe swapped the accessories before this frame's Update
      if let some (id, p, _, life) := cur then
        let items := ((parts.getD 1 "").splitOn ",").filter (· ≠ "") |>.map String.toNat! |>.toArray
        cur := some (id, p, items, life)
        cov := cov.insert "accessory swaps" (cov.getD "accessory swaps" 0 + 1)
      continue
    unless line.startsWith "F " do continue
    if dead then continue
    let some (id, p, items, life) := cur | continue
    let ctl := (words (parts.getD 0 "")).getD 3 "00000"
    let input : Controls := { left := bit ctl 0, right := bit ctl 1, jump := bit ctl 2, down := bit ctl 3, dash := bit ctl 4 }
    let n := parseState parts 1
    -- main B: through OriginalPlayerActions.accessoryFrame (scope gate + the leaf frame)
    match Lean4Terria.OriginalPlayerActions.accessoryFrame world p items input with
    | .error e => oos := oos.insert (reprStr e) (oos.getD (reprStr e) 0 + 1); dead := true
    | .ok p' =>
      frames := frames + 1
      let d := diff n p'
      -- fall damage: the native life drops exactly when Lean requested a fall Hurt
      let nlife := int (n.ints.getD 9 "0")
      if p'.fallDamage.isSome || nlife != life then
        lifeChecks := lifeChecks + 1
        if p'.fallDamage.isSome != (nlife < life) then lifeBad := lifeBad + 1
      if d.isEmpty then
        cur := some (id, p', items, nlife)
        if p'.performing.any then cov := cov.insert "extra-jump frames" (cov.getD "extra-jump frames" 0 + 1)
        if p'.sliding then cov := cov.insert "sliding frames" (cov.getD "sliding frames" 0 + 1)
        if p'.dashDelay < 0 then cov := cov.insert "dashing frames" (cov.getD "dashing frames" 0 + 1)
        if p'.fallDamage.isSome then cov := cov.insert "fall hurts" (cov.getD "fall hurts" 0 + 1)
        if p'.body.gfxOffY != 0 then cov := cov.insert "step-offset frames" (cov.getD "step-offset frames" 0 + 1)
        if p'.body.collision.up then cov := cov.insert "ceiling hits" (cov.getD "ceiling hits" 0 + 1)
      else
        failed := failed + 1; dead := true
        if shown < maxShow then
          shown := shown + 1
          IO.println s!"FAIL case {id} frame {(words (parts.getD 0 "")).getD 2 ""} ctl {ctl} items {items}: {d.toList.take 4}"
  IO.println s!"cases {cases}, frames compared {frames}, failed cases {failed}, native errors {nativeErr}"
  for (k, v) in oos.toList do IO.println s!"  outOfScope {k}: {v}"
  IO.println s!"  fall-hurt checks {lifeChecks}, mismatched {lifeBad}"
  IO.println s!"  coverage {cov.toList}"
  IO.println s!"TOTAL failures {failed + lifeBad}"
  return if failed + lifeBad == 0 && nativeErr == 0 then 0 else 1
