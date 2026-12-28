import Lean4Terria.OriginalWorld

def main (files : List String) : IO Unit := do
  for path in files do
    let bytes ← IO.FS.readBinFile path
    let archive ← IO.ofExcept (Lean4Terria.OriginalWorld.decodeArchive bytes)
    let h := archive.terrain.header
    let skeletron := path.endsWith "progress-10.wld"
    unless h.downedSkeletron == skeletron && h.downedGolem == !skeletron do
      throw (IO.userError s!"{path}: flags {h.downedSkeletron} {h.downedGolem}")
    IO.println s!"Lean reload {path}: Skeletron={h.downedSkeletron}, Golem={h.downedGolem}"
