#!/usr/bin/env python3
"""Compare the pre-integration production session with and without the recovered rolls."""
import os
import subprocess
from pathlib import Path

root = Path(__file__).resolve().parent
repo = root.parent.parent
integrated = root.parent / "original-starter-melee/1.4.5.8/integrated"

if "import Lean4Terria.OriginalPlayerRandom" in (repo / "Lean4Terria/OriginalSession.lean").read_text():
    raise SystemExit("The session already imports the recovered rolls. Use replay.sh for the isolated comparison.")

source = (integrated / "SessionReplay.lean").read_text()
source = source.replace("import Lean4Terria.OriginalSession", """import Lean4Terria.OriginalSession
import Lean4Terria.OriginalPlayerRandom""")
source = source.replace("private def replay (path : String)", "private def replay (path : String) (includeRolls : Bool)")
start = source.index('    let baseline :=')
end = source.index('    game :=', start)
source = source[:start] + '''    let grid := OriginalCollision.Grid.ofTerrain game.terrain OriginalTileRules.collision
    let itemRandom := if !includeRolls then game.itemRandom else
      let random := if idx == 0 then OriginalPlayerRandom.initialManaHeatVisuals game.itemRandom
        else game.itemRandom
      let random := OriginalPlayerRandom.crackedBrickCheck grid game.player.body false random
      let random := OriginalPlayerRandom.dirtFloorDustWithoutAllocation false random
      OriginalPlayerRandom.otherItemRevolverDecay random
    let previousLife := game.combat.slimes[0]!.life
''' + source[end:]
start = source.index("    let body := game.player.body", start)
end = source.index('  return ticks.size', start)
source = source[:start] + '''    let life := game.combat.slimes[0]!.life
    let nativeLife := num (field last "npc.life")
    if includeRolls && life != nativeLife then
      throw (IO.userError s!"{name} frame {idx+1}: Lean NPC health {life}, native {nativeLife}")
    if life != previousLife || idx + 1 == 45 || idx + 1 == 64 then
      IO.println s!"phase rolls={includeRolls}, frame {idx+1}: Lean health {life}, native health {nativeLife}"
''' + source[end:]
source = source[:source.index('private def contactBoundary')] + '''
def main (args : List String) : IO Unit := do
  let path :: _ := args | throw (IO.userError "Expected the session capture.")
  for includeRolls in [false, true] do
    discard <| replay path includeRolls
'''
source = source.replace(
    "open Lean Lean4Terria", "set_option linter.unusedVariables false\n\nopen Lean Lean4Terria")
path = root / "CompareSession.lean"
path.write_text(source)
env = {**os.environ, "LEAN_PATH": str(root / "lib")}
subprocess.run(["lean", "--run", str(path), str(integrated / "cases/wooden_sword_kill.json")],
               cwd=repo, env=env, check=True)
