import Lean.Data.Json
import Lean4Terria.OriginalDungeonSpikeBall
import Lean4Terria.OriginalForestGuideArrow
import Lean4Terria.OriginalTileRules
open Lean Lean4Terria
private def arr (j : Json) := j.getArr?.toOption.getD #[]
private def int (j : Json) := j.getInt?.toOption.getD 0
private def nat (j : Json) := (int j).toNat
private def flag (j : Json) := j.getBool?.toOption.getD false
private def str (j : Json) := j.getStr?.toOption.getD ""
private def readRng (j : Json) : UnifiedRandom :=
  ⟨(arr (j.getObjValD "table")).map (Int32.ofInt ∘ int),nat (j.getObjValD "index")⟩
private def check [BEq α] [Repr α] (label : String) (a b : α) : IO Unit := do
  unless a == b do throw (IO.userError s!"{label}: Lean {repr a}; native {repr b}")
def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "native blocked weapons JSON required")
  let j ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  let mut cases := 0
  let mut controls := 0
  let enemy := OriginalDungeonSpikeBall.spawn 2199 2416
  let npc := enemy.toCombatNpc
  let owner : OriginalStarterMelee.Owner := { position := enemy.body.position + ⟨6,1⟩ }
  let box : OriginalStarterMelee.Rect := {
    x := enemy.body.position.x.toInt32.toInt - 1
    y := enemy.body.position.y.toInt32.toInt - 1,w := 53,h := 53 }
  let grid : OriginalCollision.Grid := { width := 360,height := 600,tileAt := fun _ _ => {},rules := OriginalTileRules.collision }
  for row in arr (j.getObjValD "result") do
    let f := row.getObjValD
    let trace := (f "trace").getObjValD
    if !flag (f "invulnerable") then
      unless int (f "lostLife") > 0 && !(arr (trace "samples")).isEmpty do
        throw (IO.userError "native positive control did not hit")
      controls := controls + 1
      continue
    let random := UnifiedRandom.seed (int (f "seed"))
    check "declared entry RNG" random.state (readRng (trace "before")).state
    check "NPC life" (int ((f "before").getObjValD "life"),int ((f "after").getObjValD "life")) (100,100)
    check "NPC unchanged" (f "before").compress (f "after").compress
    check "native no hit/drop/dust" (int (f "lostLife"),(arr (trace "samples")).size,(arr (f "drops")).size,(arr (f "dust")).size) (0,0,0,0)
    let result ← if str (f "kind") == "sword" then do
        let weapon := { OriginalStarterMelee.woodenSword with damage := 40,knockBack := 2 }
        let (_,npcs,hits,after) := OriginalStarterMelee.meleeHitNpcs weapon owner
          { itemAnimation := 20,itemAnimationMax := 20 } box #[npc] none random
        check "sword no hit" hits.size 0
        check "sword leaves life" npcs[0]!.life 100
        pure after
      else do
        -- Only the NPC rejection/RNG contract is asserted against Damage_PVE;
        -- the shared arrow's complete movement phase is not this fixture.
        let arrow : OriginalForestGuideArrow.Arrow := {
          position := enemy.body.position + ⟨10,10⟩,velocity := ⟨0,0⟩,owner := 0,damage := 40,knockback := 2 }
        let after := OriginalForestGuideArrow.step { grid } arrow #[some { npc }] random
        check "arrow no hit/dust/drop" (after.hit.isSome,after.dust.size) (false,0)
        pure after.random
    check "native exit RNG" result.state (readRng (trace "after")).state
    cases := cases + 1
  IO.println s!"PASS {cases} original sword/arrow NPC70 rejection phases: no life change, hit effects, drops or RNG; {controls} native invulnerability-off positive controls actually hit"
