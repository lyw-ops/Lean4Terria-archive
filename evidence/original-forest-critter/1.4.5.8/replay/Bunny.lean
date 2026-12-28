import Lean4Terria.OriginalForestCritter
import Std.Data.HashMap

/-!
Replay of the vanilla 1.4.5.8 Guide-path bunny (`../cases/bunny.txt`, written by `probe/critter_tolean.py`).

`OriginalForestCritter.spawn` builds the bunny from its `NPC.NewNPC` bottom and is compared with the captured
state before its first update. Then every frame runs `OriginalForestCritter.update` on the Lean state of the
previous frame. The state is chained and never reloaded from the capture. The inputs are the frame's player, the
other active NPC slots and the shared `"UpdateNPCs"` stream at the bunny's turn. The outputs compared are every
listed NPC field, the stream table after the update, and `player.nearbyActiveNPCs` after the update.

usage: lean --run Bunny.lean [--mutant KIND] [--frame-height N] CASE.txt
  --mutant drop-draw   skip one draw of the stream handed to the bunny at its first frame (negative control)
  --mutant dust-draw   splash dusts draw one number each, as an on-screen desktop splash would (negative control)
  --frame-height N     FindFrame's frame height (1 = dedicated server, 40 = desktop NPC_46)
  --chain              hand each frame the stream the Lean update of the previous frame returned (only valid when the
                       watched NPC is the only one drawing, as in the arena sample); the first frame uses the capture
-/

open Lean4Terria
open Lean4Terria.OriginalForestCritter
open OriginalCollision (Grid Vector TileRules)
open OriginalWorld (Tile TileShape Liquid LiquidKind)

def int (s : String) : Int := s.toInt?.getD 0
def nat (s : String) : Nat := s.toNat?.getD 0
def f32 (s : String) : Float32 := Float32.ofBits (nat s).toUInt32
def f64 (s : String) : Float := Float.ofBits (nat s).toUInt64
def vec (s : String) : Vector :=
  match s.splitOn "," with
  | [a, b] => ⟨f32 a, f32 b⟩
  | _ => ⟨0, 0⟩

def b32 (x : Float32) : String := toString x.toBits.toNat
def bvec (v : Vector) : String := s!"{b32 v.x},{b32 v.y}"
def bb (b : Bool) : String := if b then "1" else "0"

/-- The critter in the capture's field names and encodings. -/
def fields (n : Critter) : List (String × String) :=
  let (rx, ry, rw, rh) := n.targetRect
  [("active", bb n.active), ("position", bvec n.position), ("velocity", bvec n.velocity),
   ("oldPosition", bvec n.oldPosition), ("oldVelocity", bvec n.oldVelocity), ("direction", toString n.direction),
   ("directionY", toString n.directionY), ("oldDirection", toString n.oldDirection),
   ("oldDirectionY", toString n.oldDirectionY), ("spriteDirection", toString n.spriteDirection),
   ("target", toString n.target), ("oldTarget", toString n.oldTarget), ("targetRect.X", toString rx),
   ("targetRect.Y", toString ry), ("targetRect.Width", toString rw), ("targetRect.Height", toString rh),
   ("ai0", b32 n.ai0), ("ai1", b32 n.ai1), ("ai2", b32 n.ai2), ("ai3", b32 n.ai3), ("localAI0", b32 n.localAI0),
   ("localAI1", b32 n.localAI1), ("localAI2", b32 n.localAI2), ("localAI3", b32 n.localAI3),
   ("collideX", bb n.collideX), ("collideY", bb n.collideY), ("wet", bb n.wet), ("wetCount", toString n.wetCount),
   ("lavaWet", bb n.lavaWet), ("honeyWet", bb n.honeyWet), ("shimmerWet", bb n.shimmerWet),
   ("friendly", bb n.friendly), ("catchableNPCTempImmunityCounter", toString n.catchableNPCTempImmunityCounter),
   ("netUpdate", bb n.netUpdate), ("justHit", bb n.justHit), ("gfxOffY", b32 n.gfxOffY),
   ("stepSpeed", b32 n.stepSpeed), ("stairFall", bb n.stairFall), ("frame.Y", toString n.frameY),
   ("frameCounter", toString n.frameCounter.toBits.toNat), ("timeLeft", toString n.timeLeft),
   ("defense", toString n.defense), ("dontTakeDamage", bb n.dontTakeDamage), ("homeTileX", toString n.homeTileX),
   ("homeTileY", toString n.homeTileY), ("oldHomeTileX", toString n.oldHomeTileX),
   ("oldHomeTileY", toString n.oldHomeTileY), ("homeless", bb n.homeless), ("oldHomeless", bb n.oldHomeless),
   ("soundDelay", toString n.soundDelay), ("life", toString n.life), ("lifeMax", toString n.lifeMax),
   ("width", toString n.width), ("height", toString n.height), ("type", toString n.type),
   ("npcSlots", b32 n.npcSlots), ("stinky", bb n.stinky), ("closeDoor", bb n.closeDoor),
   ("waterMovementSpeed", b32 n.waterMovementSpeed), ("releaseOwner", toString n.releaseOwner),
   ("SpawnedFromStatue", bb n.spawnedFromStatue), ("defDefense", toString n.defDefense),
   ("dryadWard", bb n.dryadWard), ("extraValue", toString n.extraValue), ("noGravity", "0"),
   ("noTileCollide", "0"), ("aiAction", "0"), ("shimmerTransparency", "0"), ("lookForHomeTimeout", "0"),
   ("despawnEncouraged", bb n.despawnEncouraged), ("aiStyle", toString n.aiStyle),
   ("knockBackResist", b32 n.knockBackResist), ("catchItem", toString n.catchItem), ("whoAmI", toString n.whoAmI)]

def pairs (ws : List String) : List (String × String) :=
  match ws with
  | k :: v :: rest => (k, v) :: pairs rest
  | _ => []

/-- Fields whose captured value differs from the critter's, as `name lean=… original=…`. -/
def diff (n : Critter) (expect : List (String × String)) : List String :=
  let mine := fields n
  expect.filterMap fun (k, v) =>
    match mine.lookup k with
    | some m => if m == v then none else some s!"{k} lean={m} original={v}"
    | none => some s!"{k} not modelled (original={v})"

structure Frame where
  number : Nat
  player : Player
  others : Array Other := #[]
  rng0 : OriginalGreenSlime.Rng := default
  rng1 : Array Int := #[]
  near0 : Float32 := 0
  near1 : Float32 := 0
  expect : List (String × String) := []
  deriving Inhabited

def setOf (ws : List String) : Array Bool := Id.run do
  let n := nat ws[0]!
  let mut a := Array.replicate n false
  for i in ws.drop 1 do a := a.set! (nat i) true
  return a

def mkTile (v : Array String) : Tile :=
  let ty := nat v[0]!
  let active := v[1]! == "1"
  let half := v[2]! == "1"
  let inActive := v[3]! == "1"
  let slope := nat v[4]!
  let amount := nat v[5]!
  let kind : LiquidKind := match nat v[6]! with | 1 => .lava | 2 => .honey | 3 => .shimmer | _ => .water
  let shape : TileShape := if half then .halfBlock else if slope > 0 then .slope slope.toUInt8 else .full
  { id := if active then some ty.toUInt16 else none, frame := if active then some (int v[8]!, int v[9]!) else none,
    wall := (nat v[7]!).toUInt16, liquid := if amount > 0 then some ⟨kind, amount.toUInt8⟩ else none, shape,
    actuated := inActive }

def main (args : List String) : IO UInt32 := do
  let mut mutant : Option String := none
  let mut frameHeight : Option Int := none
  let mut chain := false
  let mut files : List String := []
  let mut rest := args
  while !rest.isEmpty do
    match rest with
    | "--mutant" :: k :: r => mutant := some k; rest := r
    | "--frame-height" :: k :: r => frameHeight := some (int k); rest := r
    | "--chain" :: r => chain := true; rest := r
    | f :: r => files := files ++ [f]; rest := r
    | [] => rest := []
  let some file := files.head? | IO.eprintln "usage: Bunny.lean [--mutant KIND] [--frame-height N] CASE.txt"; return 2
  let text ← IO.FS.readFile file
  let mut worldLine : Array String := #[]
  let mut sets : Std.HashMap String (Array Bool) := {}
  let mut tiles : Std.HashMap (Int × Int) Tile := {}
  let mut init : List (String × String) := []
  let mut spawnLine : Array String := #[]
  let mut prettySafe : Int := -1
  let mut birds : Array (Array String × List (String × String)) := #[]
  let mut xnbs : Array (Array String) := #[]
  let mut frames : Array Frame := #[]
  for line in text.splitOn "\n" do
    let ws := (line.splitOn " ").filter (· ≠ "")
    match ws with
    | "world" :: r => worldLine := r.toArray
    | "set" :: name :: r => sets := sets.insert name (setOf r)
    | "tile" :: x :: y :: r => tiles := tiles.insert (int x, int y) (mkTile r.toArray)
    | "init" :: r => init := pairs r
    | "spawn" :: r => spawnLine := r.toArray
    | "bird" :: r => birds := birds.push (r.toArray, [])
    | "binit" :: r => birds := birds.modify (birds.size - 1) fun (b, _) => (b, pairs r)
    | "xnb" :: r => xnbs := xnbs.push r.toArray
    | ["frame", k] => frames := frames.push { number := nat k, player := { index := 0, position := ⟨0, 0⟩ } }
    | ["player", who, act, dead, ghost, px, py, w, h, aggro, anim, noAggro, talk, stinky, tank] =>
      let p : Player := { index := nat who, active := act == "1", dead := dead == "1", ghost := ghost == "1", position := ⟨f32 px, f32 py⟩, width := nat w, height := nat h, aggro := int aggro, itemAnimation := int anim, noAggro := noAggro == "1", talkNPC := int talk, stinky := stinky == "1", tankPet := int tank }
      frames := frames.modify (frames.size - 1) fun f => { f with player := p }
    | "other" :: slot :: ty :: friendly :: damage :: stinky :: px :: py :: w :: h :: tail =>
      let o : Other := { index := nat slot, type := nat ty, friendly := friendly == "1", damage := int damage, stinky := stinky == "1", position := ⟨f32 px, f32 py⟩, width := nat w, height := nat h, noTileCollide := tail == ["1"] }
      frames := frames.modify (frames.size - 1) fun f => { f with others := f.others.push o }
    | ["prettysafe", v] => prettySafe := int v
    | "rng0" :: c :: t =>
      let r : OriginalGreenSlime.Rng := ⟨(t.map fun s => Int32.ofInt (int s)).toArray, nat c⟩
      frames := frames.modify (frames.size - 1) fun f => { f with rng0 := r }
    | "rng1" :: t => frames := frames.modify (frames.size - 1) fun f => { f with rng1 := (t.map int).toArray }
    | ["near0", a, "near1", b] => frames := frames.modify (frames.size - 1) fun f => { f with near0 := f32 a, near1 := f32 b }
    | "expect" :: r => frames := frames.modify (frames.size - 1) fun f => { f with expect := pairs r }
    | _ => pure ()
  let w := worldLine.extract 0 worldLine.size ++ Array.replicate 20 "0"
  let get (n : String) : Array Bool := sets.getD n #[]
  let solidA := get "tileSolid"
  let topA := get "tileSolidTop"
  let platA := get "platforms"
  let dungeonA := get "tileDungeon"
  let ignoredA := get "ignoredByNpcStepUp"
  let turnA := get "critterThatCanTurnOnPlayers"
  let rules : UInt16 → TileRules := fun id =>
    { solid := solidA.getD id.toNat false, solidTop := topA.getD id.toNat false, platform := platA.getD id.toNat false }
  let grid : Grid := ⟨nat w[0]!, nat w[1]!, fun x y => tiles.getD ((x : Int), (y : Int)) default, rules⟩
  let dustDraw : Effects := { newDust := fun rng _ => (rng.next 2).2 }
  let world : World := { grid, worldSurface := f64 w[2]!, bottomWorld := f32 w[3]!, activeRangeX := int w[4]!, activeRangeY := int w[5]!, activeTime := int w[6]!, sWidth := int w[7]!, sHeight := int w[8]!, frameHeight := frameHeight.getD (if w[9]! == "1" then 1 else 40), frameCount := int w[10]!, dayTime := w[11]! == "1", eclipse := w[12]! == "1", slimeRain := w[13]! == "1", storming := w[14]! == "1", expertMode := w[15]! == "1", masterMode := w[16]! == "1", tileDungeon := fun t => dungeonA.getD t.toNat false, ignoredByNpcStepUp := fun t => ignoredA.getD t.toNat false, critterThatCanTurnOnPlayers := fun t => turnA.getD t false, prettySafe, effects := if mutant == some "dust-draw" then dustDraw else {} }
  -- bird births: NPC.NewNPC states and the XNB frame sizes
  let mut birdsOk := true
  for (b, expect) in birds do
    let some bird := spawnCritter world (nat b[2]!) (nat b[1]!) (int b[3]!) (int b[4]!)
      | IO.println s!"frame {b[0]!} slot {b[1]!} type {b[2]!}: no critterDefaults entry"; birdsOk := false
    let d := diff bird expect
    if !d.isEmpty then birdsOk := false
    IO.println s!"frame {b[0]!}: NewNPC(…, {b[3]!}, {b[4]!}, {b[2]!}) into slot {b[1]!}: {if d.isEmpty then s!"identical in all {expect.length} listed fields" else "DIFFERENT " ++ toString d}"
  for x in xnbs do
    let ty := nat x[0]!
    let want := (nat x[1]!, nat x[2]!, nat x[3]!)
    let ok := critterTexture ty == some want
    if !ok then birdsOk := false
    IO.println s!"NPC_{ty}.xnb {x[1]!}×{x[2]!}, npcFrameCount {x[3]!}: critterTexture {if ok then "agrees" else "DIFFERS"}, desktop FindFrame height {desktopFrameHeight ty} (dedicated server: 1)"
  if spawnLine.isEmpty then
    IO.println s!"TOTAL births {birds.size}, textures {xnbs.size}: {if birdsOk then "all identical" else "DIFFERENT"}"
    return if birdsOk then 0 else 1
  -- NewNPC: the bottom of the captured bunny before its first update
  let first := frames[0]!
  let s := spawnLine
  let slot := nat s[0]!
  let bottomX := int s[1]!
  let bottomY := int s[2]!
  let spawned := spawn world slot bottomX bottomY (f32 s[3]!) (f32 s[4]!) (f32 s[5]!) (f32 s[6]!) (int s[7]!)
  let spawnDiff := diff spawned init
  IO.println s!"NewNPC(…, {bottomX}, {bottomY}, 46, 0, ai {s[3]!} {s[4]!} {s[5]!} {s[6]!} (f32 bits), target {s[7]!}) into slot {slot}: {if spawnDiff.isEmpty then "identical to the captured state before frame " ++ toString first.number else "DIFFERENT " ++ toString spawnDiff}"
  let mut n := spawned
  let mut same := 0
  let mut different := 0
  let mut shown := 0
  let mut unsupported := 0
  let mut draws := 0
  let mut dust := 0
  let mut carried : Option OriginalGreenSlime.Rng := none
  let mut sounds := 0
  for f in frames do
    let mut rng := if chain then carried.getD f.rng0 else f.rng0
    if mutant == some "drop-draw" && f.number == first.number then rng := (rng.next 2).2
    let before := rng
    let step := update world #[f.player] f.others rng n
    if let some why := step.unsupported then
      unsupported := unsupported + 1
      if shown < 10 then IO.println s!"frame {f.number}: UNSUPPORTED {why}"; shown := shown + 1
      break
    n := step.critter
    carried := some step.rng
    let table := step.rng.table.toList.map (·.toInt)
    let tableOk := table == f.rng1.toList
    let near := step.nearby.foldl (fun acc (_, v) => acc + v) f.near0
    let nearOk := near == f.near1
    let d := diff n f.expect
    if step.rng != before then
      draws := draws + 1
    dust := dust + step.dust.size
    sounds := sounds + step.sounds.size
    if d.isEmpty && tableOk && nearOk then
      same := same + 1
    else
      different := different + 1
      if shown < 10 then
        IO.println s!"frame {f.number}: DIFFERENT stream {if tableOk then "same" else "different"}, nearbyActiveNPCs {if nearOk then "same" else "different"}, fields {d.take 6}"
        shown := shown + 1
  IO.println s!"frames with stream draws by the bunny: {draws}; splash dust requests {dust}, sound requests {sounds}"
  IO.println s!"TOTAL frames {frames.size}, identical {same}, different {different}, unsupported {unsupported} (every listed NPC field, the UpdateNPCs stream table after the bunny's update, player.nearbyActiveNPCs)"
  return if spawnDiff.isEmpty && different == 0 && unsupported == 0 then 0 else 1
