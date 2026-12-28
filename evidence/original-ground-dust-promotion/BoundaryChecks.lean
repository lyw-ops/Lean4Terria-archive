import Lean4Terria.OriginalCombat.Dust
import Lean4Terria.OriginalBasicDustDraw
open Lean4Terria OriginalForestGuideArrow OriginalBasicDustDraw
private def ensure (ok : Bool) (message : String) : IO Unit :=
  unless ok do throw (IO.userError message)
def main : IO Unit := do
  let view : Viewport := {position := ⟨0,0⟩,width:=1920,height:=1080}
  let mut special : Array DustParticle := #[]
  for typeId in #[4,5,6,26,29,45,172] do
    let slot := special.size
    special := special.push {
      slot, request:={position:=⟨4000,4000⟩,width:=16,height:=16,typeId}
      position:=⟨4000,4000⟩,velocity:=⟨1,1⟩,frame:=⟨10*typeId,0,8,8⟩,scale:=1 }
  let advanced := advanceParticles special 0 view
  ensure (reprStr advanced == reprStr special) "basic update helper altered a specialized particle"
  let drawn := drawParticles special 0 view (fun _ _ => 0x000000ff)
  ensure (reprStr drawn.particles == reprStr special) "basic draw helper altered specialized dust"
  ensure drawn.sprites.isEmpty "basic draw helper emitted a specialized dust sprite"
  for id in #[0,1,2,7,8,9,10,11] do ensure (supportsBasicGround id) "missing established ground type"
  ensure (!(supportsBasicGround 172) && !(supportsBasicGround 6)) "special dispatch guard missing"
  IO.println "PASS unsupported 4/5/6/26/29/45/172 remain unchanged; no specialized sprites; all eight basic IDs supported"
