import Lean4Terria.OriginalSession
import Lean

open Lean Lean4Terria
open OriginalLiquid (M Runtime)
open OriginalItems (Inventory Stack)
open OriginalSession (State)
open OriginalCollision (single tileIndex)

private def int (j : Json) (key : String) : Int := (j.getObjValAs? Int key).toOption.getD 0
private def arr (j : Json) (key : String) : Array Json := (j.getObjValAs? (Array Json) key).toOption.getD #[]
private def ints (j : Json) : Array Int :=
  (j.getArr?.toOption.getD #[]).map fun v => match v with
  | .bool b => if b then 1 else 0
  | v => v.getInt?.toOption.getD 0

private def pack (c : OriginalLiquid.Cell) : Int :=
  c.liquid + c.kind * 256 + (if c.skip then 1024 else 0) + (if c.checking then 2048 else 0) +
    (if c.active then 4096 else 0) + (if c.halfBrick then 8192 else 0) + (if c.actuated then 16384 else 0) +
    c.slope * 32768 + c.type * 262144

private def arena (runtime : Runtime) (a : Json) : Runtime := Id.run do
  if a.isNull then return runtime
  let box := ints (a.getObjValD "box")
  let setup : M Unit := do
    for x in [box[0]!.toNat : box[2]!.toNat + 1] do
      for y in [box[1]!.toNat : box[3]!.toNat + 1] do
        OriginalLiquid.setCell x y {}
    for t in arr a "tiles" do
      let v := ints t
      let shape : OriginalWorld.TileShape := if v[4]! != 0 then .halfBlock
        else if v[3]! != 0 then .slope v[3]!.toNat.toUInt8 else .full
      OriginalLiquid.setCell v[0]! v[1]! { id := some v[2]!.toNat.toUInt16, shape }
    for t in arr a "liquids" do
      let v := ints t
      OriginalLiquid.modCell v[0]! v[1]! fun c => { c with liquid := v[2]!.toNat, kind := v[3]!.toNat }
  return (runtime.run setup).2.takeChanges.2

private def sparse (inventory : Inventory) : Array (Array Int) := inventory.zipIdx.filterMap fun (slot, i) => do
  let stack ← slot
  guard (stack.count > 0)
  return #[i, stack.item.toNat, stack.count]

private def asMouse (stack : Option Stack) : Array Int :=
  match stack with
  | some s => if s.count > 0 then #[s.item.toNat, s.count] else #[0,0]
  | none => #[0,0]

private def checked [BEq α] [Repr α] (left right : α) (tag : String) : IO Unit := do
  unless left == right do throw (IO.userError s!"{tag} mismatch — Lean {repr left}, native {repr right}")

private def replay (game : State) (sc : Json) : IO (Nat × Nat) := do
  let name ← IO.ofExcept (sc.getObjValAs? String "name")
  let some runtime := game.liquids | throw (IO.userError "Missing runtime")
  let runtime := arena runtime (sc.getObjValD "arena")
  let position : OriginalCollision.Vector := ⟨single (int sc "stand" * 16), single (int sc "floor" * 16 - 42)⟩
  let body := { game.player.body with position, fallStart := tileIndex position.y }
  let items := (arr sc "inv0").foldl (fun (slots : Inventory) row => Id.run do
    let row := ints row
    if row[0]! ≥ 58 then return slots
    return slots.set! row[0]!.toNat (some (.ofItem row[1]!.toNat.toUInt16 row[2]!.toNat)))
    (Array.replicate 58 none)
  let m := ints (sc.getObjValD "mouse0")
  let mouse := if m[1]! > 0 then some (.ofItem m[0]!.toNat.toUInt16 m[1]!.toNat) else none
  let mut game := { game.setCarriedItems items with
    terrain := runtime.terrain
    liquids := some runtime
    player := { game.player with body }
    mouseItem := mouse }
  let frames := arr sc "frames"
  let touched := (frames.foldl (fun (set : Std.HashSet (Int × Int)) frame =>
    (arr frame "cells").foldl (fun set change =>
      let row := ints change
      set.insert (row[0]!,row[1]!)) set) {}).toArray
  let mut cells : Std.HashMap (Int × Int) Int := touched.foldl (fun m (x,y) =>
    m.insert (x,y) (pack (runtime.liquid.cell x y))) {}
  let mut uses := 0
  let mut selected := (max 0 (int frames[0]! "selected")).toNat
  let firstBaseline := int frames[0]! "player_draws"
  let baseline := int frames[1]! "player_draws"
  for f in frames do
    let t := int f "t"
    let p := f.getObjValD "player"
    let step := s!"{name} frame {t}"
    let tx := int p "tileTargetX"
    let ty := int p "tileTargetY"
    let target : Option OriginalMining.Cell := if tx ≥ 0 && ty ≥ 0 then some ⟨tx.toNat,ty.toNat⟩ else none
    let held := (p.getObjValAs? Bool "controlUseItem").toOption.getD false
    let before := game
    if name == "scoop_water" && t == 3 then
      let audible := game.step {} selected held target (bucketSplashReady := true)
      let want := (game.itemRandom.next (-10) 11).1
      checked (audible.bucketSplash.bind (·.pitchDraw)) (some want) "audible bucket pitch"
      checked audible.collected false "bucket transformation counted as ground pickup"
    game := game.step {} selected held target
    if (name == "scoop_water" || name == "pour_water" || name == "mouse_item") && t == 3 then
      let event := game.bucketSplash
      checked (event.any (·.pickupBefore)) (name == "scoop_water") (step ++ " pickup before splash")
      checked (event.any (·.pickupAfter)) (name == "pour_water") (step ++ " pickup after splash")
    if name == "scoop_water" && t == 13 then
      checked (game.bucketSplash.any (·.pickupBefore)) false "direct bucket merge pickup"
    selected := (max 0 (int f "selected")).toNat
    let some r := game.liquids | throw (IO.userError "Missing game runtime")
    let oldDraws := (before.liquids.map (·.liquid.draws)).getD 0
    let s := r.liquid
    checked (game.itemUse.itemAnimation : Int) (int p "itemAnimation") (step ++ " animation")
    checked (game.itemUse.itemTime : Int) (int p "itemTime") (step ++ " use time")
    checked (sparse game.carriedItems) ((arr f "inv").map ints |>.filter (·[0]! < 58)) (step ++ " inventory")
    let mouse := ints (f.getObjValD "mouse")
    checked (asMouse game.mouseItem) (if mouse[1]! > 0 then mouse.extract 0 2 else #[0,0]) (step ++ " mouse")
    let queue := (s.liquid.extract 0 s.numLiquid).flatMap fun e => #[e.x,e.y,e.kill,e.delay]
    checked queue (ints (f.getObjValD "queue")) (step ++ " queue")
    let buffer := (s.buffer.extract 0 s.numBuffer).flatMap fun (x,y) => #[x,y]
    checked buffer (ints (f.getObjValD "buffer")) (step ++ " buffer")
    if (f.getObjValAs? Bool "liquid").toOption.getD false then
      checked ((s.draws - oldDraws : Nat) : Int) (int f "liquid_draws") (step ++ " liquid draws")
    let excess := (int f "player_draws" - (if t == 1 then firstBaseline else baseline)).toNat
    let expectedRng := (List.range excess).foldl (fun r _ => r.nextInt.2) before.itemRandom
    checked game.itemRandom.nextInt.1 expectedRng.nextInt.1 (step ++ " player draws")
    for change in arr f "cells" do
      let row := ints change
      cells := cells.insert (row[0]!, row[1]!) row[2]!
    for (x,y) in touched do
      let native := cells[(x,y)]!
      let state := s.cell x y
      checked (pack state) native s!"{step} cell ({x}, {y})"
      let visible := OriginalLiquid.Cell.ofTile ((game.terrain.tile? x.toNat y.toNat).getD default)
      unless visible.id == state.id && visible.shape == state.shape && visible.liquid == state.liquid &&
          (visible.liquid == 0 || visible.kind == state.kind) do
        throw (IO.userError s!"{step} terrain was not committed at ({x},{y})")
    let invWorld (a : Array (Array Int)) : Array (Int × Int) :=
      a.foldl (fun counts row =>
        let ty := row[1]!
        if let some n := counts.findIdx? (·.1 == ty) then
          counts.modify n (fun (ty, v) => (ty,v + row[2]!))
        else counts.push (ty,row[2]!)) #[] |>.qsort (fun a b => a.1 < b.1)
    let world := game.worldItems.zipIdx.filterMap fun (drop, k) =>
      drop.map fun d => #[(k : Int), d.stack.item.toNat, d.stack.count]
    checked (invWorld world) (invWorld ((arr f "items").map ints)) (step ++ " world drops")
    if game.bucketSplash.isSome then uses := uses + 1
  IO.println s!"{name}: {frames.size} frames, {uses} committed uses"
  return (frames.size, uses)

def main (args : List String) : IO Unit := do
  let world :: first :: rest := args | throw (IO.userError "Expected world then cases")
  let scenarios := first :: rest
  let terrain ← IO.ofExcept (OriginalWorld.decode (← IO.FS.readBinFile world))
  let sample ← IO.ofExcept (Json.parse (← IO.FS.readFile first))
  let seed := int sample "loader_seed"
  let game ← IO.ofExcept <| OriginalSession.startWithLiquids terrain (UnifiedRandom.seed seed)
  let mut numFrames := 0
  let mut numUses := 0
  let mut failures := 0
  for path in scenarios do
    let data ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
    try
      checked (int data "loader_seed") seed path
      let (frames, uses) ← replay game data
      numFrames := numFrames + frames
      numUses := numUses + uses
    catch err =>
      failures := failures + 1
      IO.eprintln err
  IO.println s!"{scenarios.length - failures}/{scenarios.length} scenarios, {numFrames} state frames and {numUses} bucket uses"
  if failures > 0 then throw (IO.userError "Session comparisons failed")
