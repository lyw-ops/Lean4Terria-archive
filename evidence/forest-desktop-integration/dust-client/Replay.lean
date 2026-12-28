import Lean.Data.Json
import Lean4Terria.OriginalForestGuideArrow

open Lean Lean4Terria OriginalForestGuideArrow

private def item (row : Json) (key : String) := row.getObjValD key
private def array (row : Json) := row.getArr?.toOption.getD #[]
private def num (row : Json) := row.getNat?.toOption.getD 0
private def f32 (raw : Json) := Float32.ofBits (num raw).toUInt32
private def vector (raw : Json) : OriginalCollision.Vector :=
  let v := array raw
  ⟨f32 v[0]!, f32 v[1]!⟩
private def vecBits (v : OriginalCollision.Vector) := (v.x.toBits, v.y.toBits)
private def dust (row : Json) : DustParticle := {
  slot := num (item row "slot")
  request := {
    position := vector (item row "position"), width := 10, height := 10
    typeId := num (item row "type"), alpha := num (item row "alpha") }
  position := vector (item row "position")
  velocity := vector (item row "velocity")
  scale := f32 (item row "scale")
  rotation := f32 (item row "rotation")
  frame := ⟨0, 0, 8, 8⟩ }

def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "Expected original Dust trace")
  let rows := array (← IO.ofExcept (Json.parse (← IO.FS.readFile path)))
  let view : Viewport := ⟨⟨1750, 1820⟩, 1120, 704⟩
  let rng := item rows[0]! "rng"
  let mut active := (array (item rows[0]! "dust")).map (some ∘ dust)
  let mut passes := 0
  for i in [1:rows.size] do
    let row := rows[i]!
    unless item row "rng" == rng do throw (IO.userError s!"{i}: native phase RNG advanced")
    active := active.map (fun entry => entry.bind fun p => p.advance view)
    for (native, slot) in (array (item row "dust")).zipIdx do
      let expected := dust native
      let isActive := (item native "active").getBool?.toOption.getD false
      let current := active[slot]!
      unless current.isSome == isActive do throw (IO.userError s!"frame {i} slot {slot}: activity mismatch")
      if let some current := current then
        let actualFields := (vecBits current.position, vecBits current.velocity, current.scale.toBits, current.rotation.toBits)
        let expectedFields := (vecBits expected.position, vecBits expected.velocity, expected.scale.toBits, expected.rotation.toBits)
        unless actualFields == expectedFields do
          throw (IO.userError s!"frame {i} slot {slot}: {repr actualFields} vs {repr expectedFields}")
      passes := passes + 1
  IO.println s!"{passes} native Dust.UpdateDust slot/frames matched. Position, velocity, scale, rotation and expiry; unchanged RNG."
