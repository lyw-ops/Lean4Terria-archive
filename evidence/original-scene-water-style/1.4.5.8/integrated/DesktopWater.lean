import Lean4Terria.OriginalDesktopLiquid
import Lean4Terria.OriginalWorldExport

open Lean4Terria OriginalWorld OriginalDesktopLiquid

private def checkResult (check : Bool) (reason : String) : IO Unit :=
  unless check do throw (IO.userError reason)

def main (args : List String) : IO Unit := do
  let [src, dst] := args | throw (IO.userError "Expected source and destination")
  let archive ← IO.ofExcept (decodeArchive (← IO.FS.readBinFile src))
  let h := archive.terrain.header
  let x := h.spawnX - 16
  let y := h.spawnY - 4
  let mut fountain := archive.terrain
  for dx in [:2] do
    for dy in [:4] do
      let tile : Tile := { id := some 207, frame := some (144 + dx * 18, 72 + dy * 18) }
      fountain := (fountain.replaceTile (x + dx) (y + dy) tile).getD fountain
  archive.exportCopy fountain dst
  let center := (h.spawnX * 16, h.spawnY * 16 - 21)
  let player := (OriginalCollision.single (center.1 - 10), OriginalCollision.single (center.2 - 21))
  let view : Viewport := ⟨(center.1 : Int) - 560, (center.2 : Int) - 352, 1120, 704⟩
  let state : OriginalSceneWaterStyle.State := OriginalSceneWaterStyle.State.teleported
  let step := fun terrain view => updateSceneWater state view terrain player 1 false
  let bloodMoon := { fountain with header := { h with dayTime := false, bloodMoon := true } }
  let cases := #[
    ("water", step archive.terrain view),
    ("fountain", step fountain view),
    ("blood-moon-fountain", step bloodMoon view),
    ("blood-moon-no-fountain", step bloodMoon { view with x := view.x + 4096 })]
  for (name, st) in cases do
    let color := (st.metrics.map (·.activeFountainColor)).getD (-2)
    IO.println s!"{name} {st.waterStyle} {color}"
  checkResult (cases.map (fun (name, st) => (name, st.waterStyle)) ==
    #[("water", 0), ("fountain", 2), ("blood-moon-fountain", 2), ("blood-moon-no-fountain", 9)])
    "desktop style selection"
  let mut snowy : Terrain := {
    header := { h with width := 1000, height := 600, surface := 250, rockLayer := 350 }
    columns := Array.replicate 1000 #[⟨600, {}⟩] }
  for x in [450:501] do
    for y in [145:175] do
      snowy := (snowy.replaceTile x y { id := some 147 }).getD snowy
  let viewport : Viewport := ⟨7440, 2848, 1120, 704⟩
  let mut scene : OriginalSceneWaterStyle.State := {}
  for draw in [:32] do
    scene := updateSceneWater scene viewport snowy (7990,3179) 0 false
    checkResult (scene.bg.bgStyle == (if draw < 30 then 0 else 7)) s!"background selection at draw {draw}"
    checkResult (scene.waterStyle == (if draw < 31 then 0 else 5)) s!"render-target style at draw {draw}"
  let sparse := { snowy with header := { snowy.header with skyblock := true } }
  checkResult (skyblockLowTilesAtLoad sparse) "sparse skyblock threshold"
  let dense := { sparse with columns := Array.replicate 1000 #[⟨600, { id := some 1 }⟩] }
  checkResult (!skyblockLowTilesAtLoad dense) "dense skyblock threshold"
  IO.println "32 ordered sky-to-snow background frames and two density cases passed"
