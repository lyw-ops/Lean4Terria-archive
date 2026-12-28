import Lean.Data.Json
import Lean4Terria.OriginalWiringSwitches
/-! Press-by-press replay of the native wiring capture (replay-input.json, from compact.py).
Nothing is injected after the start: terrain and Main.rand are carried by Lean across both presses of
every switch. Compared per press: the ordered events (HitSwitch, Mech sound request and resolved
volume/pan/pitch bits, TripWire, HitWire colour and start count, every HitWireSingle visit,
ActuateForced/ReActive/DeActive, SquareTileFrame, every TileFrame, AddWater), the complete RNG
table + inext after the press, and every box cell (active, type, inActive, actuator, wires, wall, liquid,
half, slope; frameX/frameY of frame-important cells). -/
open Lean Lean4Terria OriginalCollision OriginalWorld OriginalWiringSwitches

private def arr (j : Json) := j.getArr?.toOption.getD #[]
private def n (j : Json) := j.getNat?.toOption.getD 0
private def i (j : Json) := j.getInt?.toOption.getD 0
private def b (j : Json) := j.getBool?.toOption.getD false
private def s (j : Json) := j.getStr?.toOption.getD ""
private def f := Json.getObjValD
private def bits (j : Json) : Float32 := Float32.ofBits (n j).toUInt32

private def rngOf (j : Json) : UnifiedRandom :=
  let a := arr j
  ⟨(a.extract 0 56).map fun x => Int32.ofInt (i x), n a[56]!⟩
private def rngList (r : UnifiedRandom) : Array Int := (r.state.1.map Int32.toInt).push r.state.2

/-- Native cell: [x, y, active, type, frameX, frameY, inActive, actuator, wires, wall, liquid, half, slope]. -/
private def tileOf (c : Array Json) : Tile :=
  let active := n c[2]! == 1
  let id := n c[3]!
  { id := if active then some id.toUInt16 else none
    frame := if active && Tables.frameImportant id then some (i c[4]!, i c[5]!) else none
    actuated := n c[6]! == 1, actuator := n c[7]! == 1, wires := (n c[8]!).toUInt8, wall := (n c[9]!).toUInt16
    liquid := if n c[10]! > 0 then some ⟨.water, (n c[10]!).toUInt8⟩ else none
    shape := if n c[11]! == 1 then .halfBlock else if n c[12]! != 0 then .slope (n c[12]!).toUInt8 else .full }

private def emptyTerrain (w h : Nat) : Terrain :=
  { header := { name := "wiring fixture", seed := "", generatorVersion := 0, id := 0, width := w, height := h,
                gameMode := 0, spawnX := 0, spawnY := 0, surface := 60, rockLayer := 110, sectionOffsets := #[] }
    columns := Array.replicate w #[{ endY := h, tile := default }] }

private def nativeEvent (e : Json) : String :=
  let xy := s!"{i (f e "x")},{i (f e "y")}"
  match s (f e "kind") with
  | "hitSwitch" => s!"hitSwitch {xy}"
  | "soundRequest" => s!"sound type{n (f e "type")} {xy} style{n (f e "style")} vol{n (f e "volume")} pitch{n (f e "pitch")}"
  | "soundReturn" => if b (f e "played") then s!"played vol{n (f e "volume")} pan{n (f e "pan")} pitch{n (f e "pitch")}" else "silent"
  | "tripWire" => s!"tripWire {xy} {i (f e "w")}x{i (f e "h")}"
  | "hitWire" => s!"hitWire color{n (f e "color")} starts{n (f e "starts")}"
  | "visit" => s!"visit {xy}"
  | "actuateForced" => s!"actuateForced {xy}"
  | "reActive" => s!"reActive {xy}"
  | "deActive" => s!"deActive {xy}"
  | "square" => s!"square {xy} reset={b (f e "reset")}"
  | "tileFrame" => s!"tileFrame {xy} reset={b (f e "reset")} noBreak={b (f e "noBreak")}"
  | "addWater" => s!"addWater {xy}"
  | k => s!"?{k} {xy}"

private def leanEvent : Event → Array String
  | .hitSwitch x y => #[s!"hitSwitch {x},{y}"]
  | .sound req played => #[s!"sound type{req.typeId} {req.x},{req.y} style{req.style} vol{req.volumeScale.toBits} pitch{req.pitchOffset.toBits}",
      match played with
      | some p => s!"played vol{p.volume.toBits} pan{p.pan.toBits} pitch{p.pitch.toBits}"
      | none => "silent"]
  | .tripWire x y w h => #[s!"tripWire {x},{y} {w}x{h}"]
  | .hitWire c k => #[s!"hitWire color{c} starts{k}"]
  | .visit x y => #[s!"visit {x},{y}"]
  | .actuateForced x y => #[s!"actuateForced {x},{y}"]
  | .reActive x y => #[s!"reActive {x},{y}"]
  | .deActive x y => #[s!"deActive {x},{y}"]
  | .square x y => #[s!"square {x},{y} reset=false"]
  | .tileFrame x y => #[s!"tileFrame {x},{y} reset=false noBreak=false"]
  | .addWater x y => #[s!"addWater {x},{y}"]

private def cellKey (t : Tile) : String :=
  let fr := match t.frame with | some (x, y) => s!"{x},{y}" | none => "-"
  s!"{repr t.id} f{fr} off{t.actuated} act{t.actuator} w{t.wires} wall{t.wall} liq{repr (t.liquid.map (·.amount))} {repr t.shape}"

def main (args : List String) : IO UInt32 := do
  let [path] := args | throw (IO.userError "usage: wiringreplay replay-input.json")
  let j ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  let mut total := 0
  let mut passed := 0
  let mut events := 0
  for sc in arr (f j "scenarios") do
    let name := s (f sc "name")
    let rules : Rules :=
      { maxTilesX := n (f sc "maxTilesX"), maxTilesY := n (f sc "maxTilesY"),
        worldSurface := ((f sc "worldSurface").getNum?.toOption.map (·.toFloat)).getD 0 }
    let sp := arr (f sc "screenPosition")
    let sound : Sound :=
      { context := { audioSupported := true, soundVolume := bits (f j "soundVolume"),
                     cameraCenter := ⟨Float32.ofNat (n sp[0]!) + 960, Float32.ofNat (n sp[1]!) + 540⟩ } }
    let mut terrain := emptyTerrain rules.maxTilesX rules.maxTilesY
    for c in arr (f sc "startBox") do
      let c := arr c
      terrain := (terrain.replaceTile (n c[0]!) (n c[1]!) (tileOf c)).getD terrain
    let seeded := UnifiedRandom.seed (i (f sc "seed"))
    if rngList seeded != (arr (f sc "startRng")).map i then throw (IO.userError s!"{name}: start RNG differs from seed")
    let mut st : State := { terrain, random := seeded }
    let mut scPass := 0
    let mut first : Option String := none
    let presses := arr (f sc "presses")
    for (pr, k) in presses.toList.zipIdx do
      total := total + 1
      let o := hitSwitch rules sound (i (f pr "x")) (i (f pr "y")) st
      st := o.state
      let mut diffs : Array String := #[]
      if let some u := o.unsupported then diffs := diffs.push s!"unsupported: {u}"
      let ne := (arr (f pr "events")).map nativeEvent
      let le := o.events.foldl (fun a e => a ++ leanEvent e) #[]
      events := events + ne.size
      if ne != le then
        let idx := (List.range (max ne.size le.size)).find? (fun q => ne[q]? != le[q]?) |>.getD 0
        diffs := diffs.push s!"event {idx}: Lean {le[idx]?} native {ne[idx]?} (Lean {le.size}, native {ne.size})"
      if rngList st.random != (arr (f pr "rng")).map i then diffs := diffs.push s!"RNG after press: Lean inext {st.random.state.2}"
      for c in arr (f pr "box") do
        let c := arr c
        let lt := (st.terrain.tile? (n c[0]!) (n c[1]!)).getD default
        if cellKey lt != cellKey (tileOf c) then
          diffs := diffs.push s!"cell {n c[0]!},{n c[1]!}: Lean {cellKey lt} native {cellKey (tileOf c)}"
      if diffs.isEmpty then
        passed := passed + 1; scPass := scPass + 1
      else if first.isNone then first := some s!"press {k + 1}: {diffs.toList.take 3}"
    IO.println s!"{if scPass == presses.size then "ok  " else "FAIL"} {name} {scPass}/{presses.size} presses{(first.map (" first " ++ ·)).getD ""}"
  IO.println s!"total {passed}/{total} presses; {events} native events compared"
  return if passed == total then 0 else 1
