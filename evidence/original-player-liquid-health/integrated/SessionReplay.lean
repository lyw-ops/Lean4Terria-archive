import Lean.Data.Json
import Lean4Terria.OriginalSession

open Lean Lean4Terria Lean4Terria.OriginalPlayerLiquidHealth

def arr (j : Json) : Array Json := (j.getArr?).toOption.getD #[]
def field (j : Json) (k : String) : Json := (j.getObjVal? k).toOption.getD .null
def int (j : Json) : Int := match j with
  | .bool b => if b then 1 else 0
  | j => (j.getInt?).toOption.getD 0
def ints (j : Json) : Array Int := (arr j).map int
def gI (j : Json) (k : String) : Int := int (field j k)
def gB (j : Json) (k : String) : Bool := (j.getObjValAs? Bool k).toOption.getD false
def f32 (j : Json) : Float32 := match j.getNum? with
  | .ok n => n.toFloat.toFloat32
  | .error _ => 0
def vec (j : Json) : OriginalCollision.Vector := let a := arr j; ⟨f32 a[0]!, f32 a[1]!⟩

def healthOf (p : Json) (bt bm hc : Json) : Health :=
  { statLife := gI p "statLife", statLifeMax := gI p "statLifeMax", statLifeMax2 := gI p "statLifeMax2",
    breath := gI p "breath", breathMax := gI p "breathMax", breathCD := gI p "breathCD",
    lifeRegen := gI p "lifeRegen", lifeRegenCount := gI p "lifeRegenCount", lifeRegenTime := f32 (field p "lifeRegenTime"),
    immune := gB p "immune", immuneTime := gI p "immuneTime", immuneNoBlink := gB p "immuneNoBlink",
    hurtCooldowns := ints hc, lavaTime := gI p "lavaTime", lavaMax := gI p "lavaMax",
    buffType := (ints bt).map (·.toNat), buffTime := ints bm, onFire := gB p "onFire", lavaWet := gB p "lavaWet",
    dead := gB p "dead", respawnTimer := gI p "respawnTimer" }

def fixture (base : OriginalWorld.Terrain) (sample : Json) : OriginalWorld.Terrain := Id.run do
  let arena := field sample "arena"
  let box := ints (field arena "box")
  let mut terrain := base
  if box.size == 4 then
    for x in [box[0]!.toNat:box[2]!.toNat + 1] do
      for y in [box[1]!.toNat:box[3]!.toNat + 1] do
        terrain := (terrain.replaceTile x y {}).getD terrain
  for value in arr (field arena "tiles") do
    let v := ints value
    let shape : OriginalWorld.TileShape := if v[4]! != 0 then .halfBlock else
      if v[3]! != 0 then .slope v[3]!.toNat.toUInt8 else .full
    terrain := (terrain.replaceTile v[0]!.toNat v[1]!.toNat { id := some v[2]!.toNat.toUInt16, shape }).getD terrain
  for value in arr (field arena "liquids") do
    let v := ints value
    let x := v[0]!.toNat
    let y := v[1]!.toNat
    let kind : OriginalWorld.LiquidKind := match v[3]! with | 1 => .lava | 2 => .honey | 3 => .shimmer | _ => .water
    let tile := (terrain.tile? x y).getD default
    terrain := (terrain.replaceTile x y { tile with liquid := some ⟨kind, v[2]!.toNat.toUInt8⟩ }).getD terrain
  return terrain

def fields (h : Health) : Array Int :=
  #[h.statLife, h.statLifeMax2, h.breath, h.breathCD, h.lifeRegen, h.lifeRegenCount,
    h.lifeRegenTime.toBits.toNat, h.immune.toNat, h.immuneTime, h.immuneNoBlink.toNat,
    h.lavaTime, h.lavaMax, h.lavaWet.toNat, h.dead.toNat, h.respawnTimer] ++
  h.hurtCooldowns ++ h.buffType.map Int.ofNat ++ h.buffTime

def restorePosition (state : OriginalSession.State) (p : Json) : OriginalSession.State :=
  let position := vec (field p "position")
  let velocity := vec (field p "velocity")
  let player := { state.player with body := { state.player.body with position, velocity } }
  let playerLiquid : OriginalPlayerWet.Liquid := {
    wet := gB p "wet", lavaWet := gB p "lavaWet", honeyWet := gB p "honeyWet", wetCount := gI p "wetCount" |>.toNat }
  { state with player, playerLiquid }

def replay (base : OriginalWorld.Terrain) (sample : Json) : IO Nat := do
  let terrain := fixture base sample
  let start ← IO.ofExcept (OriginalSession.start terrain)
  let st := field sample "start"
  let health := healthOf (field st "player") (field st "buffType") (field st "buffTime") (field st "hurtCooldowns")
  let mut state := { start with health }
  let mut prev := field st "player"
  let mut total := 0
  for frame in arr (field sample "frames") do
    let keys := (arr (field frame "keys")).map fun it => it.getStr?.toOption.getD ""
    let input : OriginalPlayerMovement.Controls := {
      left := keys.contains "Left", right := keys.contains "Right", jump := keys.contains "Jump", down := keys.contains "Down" }
    state := (restorePosition state prev).step input 0 false none
    let p := field frame "player"
    let wanted := healthOf p (field frame "buffType") (field frame "buffTime") (field frame "hurtCooldowns")
    if let some i := ((fields state.health).zip (fields wanted)).findIdx? (fun (a, b) => a != b) then
      throw (IO.userError s!"{field sample "name"} T{gI frame "t"} at field {i}: {(fields state.health)[i]!} vs {(fields wanted)[i]!}")
    if state.playerLiquid.lavaWet != wanted.lavaWet then
      throw (IO.userError s!"liquid/health disagree at T{gI frame "t"} in {field sample "name"}")
    total := total + 1
    prev := p
  IO.println s!"{field sample "name"}: {total} session ticks"
  return total

def respawn (base : OriginalWorld.Terrain) (native : Json) : IO Unit := do
  let start ← IO.ofExcept (OriginalSession.start base)
  let mut comparisons := 0
  for maxLife in [100, 180, 220, 500] do
    let p := field native s!"{maxLife}.start"
    let health := healthOf p .null .null .null
    let h := { health with hurtCooldowns := Array.replicate 6 0 }
    let mut state := restorePosition { start with health := h } p
    for tick in [1, 2, 3] do
      state := state.step {} 0 false none
      let n := field native s!"{maxLife}.{tick}"
      let expected := healthOf n .null .null .null
      let got := fields state.health
      unless got.extract 0 15 == (fields expected).extract 0 15 &&
          state.player.body.position == vec (field n "position") && state.player.body.velocity == vec (field n "velocity") do
        throw (IO.userError s!"respawn {maxLife} T{tick}: {got.extract 0 15} at {repr state.player.body.position} vs {(fields expected).extract 0 15} at {repr (vec (field n "position"))}")
      comparisons := comparisons + 1
  IO.println s!"Respawn {comparisons}/{comparisons} ticks across four max-life values, including position and velocity"

def main (args : List String) : IO Unit := do
  let wld :: respawnPath :: inputs := args | throw (IO.userError "Expected world, respawn capture and health captures")
  let base ← IO.ofExcept (OriginalWorld.decode (← IO.FS.readBinFile wld))
  let native ← IO.ofExcept (Json.parse (← IO.FS.readFile respawnPath))
  respawn base native
  let mut total := 0
  for path in inputs do
    let sample ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
    total := total + (← replay base sample)
  IO.println s!"TOTAL {total} production session ticks"
