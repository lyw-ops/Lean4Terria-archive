import Lean4Terria.OriginalBankProjectiles
import Lean4Terria.OriginalTileRules
open Lean4Terria Lean4Terria.OriginalBankProjectiles OriginalCollision
#eval show IO Unit from do
  let bytes ← IO.FS.readBinFile ".lake/original-bank-projectiles/probe/source/seed42_small.wld"
  let t ← IO.ofExcept ((OriginalWorld.decode bytes).mapError IO.userError)
  let grid := Grid.ofTerrain t OriginalTileRules.collision
  for y in [293:298] do
    let mut row := s!"{y} "
    for x in [2016:2024] do
      let tile := grid.tileAt x y
      row := row ++ s!" {tile.id}/{repr tile.shape}"
    IO.println row
  let pos : Vector := ⟨Float32.ofBits 0x46fc7a27, Float32.ofBits 0x459328cd⟩
  let vel : Vector := ⟨Float32.ofBits 0xbf716471, Float32.ofBits 0x40833335⟩
  let old : Vector := ⟨Float32.ofBits 0x46fc7c0a, Float32.ofBits 0x45930800⟩
  let pet : Chester.Pet := { position := pos, velocity := vel, oldPosition := old, frame := 4, direction := -1, spriteDirection := -1, timeLeft := 1 }
  let owner : Chester.Owner := { position := ⟨Float32.ofBits 0x46fc4000, Float32.ofBits 0x45923000⟩, velocity := ⟨0, 0⟩, direction := -1 }
  let a := Chester.ai grid owner pet
  IO.println s!"after ai pos {a.position.x} {a.position.y} vel {a.velocity.x} {a.velocity.y}"
  let c : Vector := ⟨a.position.x + 10, a.position.y + 10⟩
  let tl : Vector := ⟨c.x - 10, c.y - 10⟩
  let fallThrough : Bool := decide (owner.position.y + 42 - 12 > a.position.y + 20)
  let r := tileCollision grid tl a.velocity 20 20 { fallThrough, fall2 := fallThrough, ignoreDoors := true, hoik := true }
  IO.println s!"fallThrough {fallThrough} tileCollision {r.displacement.x} {r.displacement.y} above {r.hitAbove} below {r.hitBelow}"
  let s := slopeCollision grid tl r.displacement 20 20 (fall := true)
  IO.println s!"slope pos {s.position.x} {s.position.y} vel {s.velocity.x} {s.velocity.y}"
  let s2 := slopeCollision grid tl r.displacement 20 20 (fall := false)
  IO.println s!"slope(fall false) pos {s2.position.x} {s2.position.y} vel {s2.velocity.x} {s2.velocity.y}"
