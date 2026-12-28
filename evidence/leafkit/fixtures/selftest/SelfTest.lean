import Lean.Data.Json
import LeafkitFixtures.World

/-! fixtures self-test: the Lean builder must reproduce the original's tiles (same checksum) for every scene. -/
open Lean LeafkitFixtures.World

def main (args : List String) : IO UInt32 := do
  let mut n := 0
  for path in args do
    let lines ← IO.Process.output { cmd := "/usr/bin/gzip", args := #["-dc", "--", path] }
    for line in lines.stdout.splitOn "\n" do
      if line.all Char.isWhitespace then continue
      let rec ← IO.ofExcept (Json.parse line)
      let f := (rec.getObjValD "out").getObjValD "fixture"
      let d ← IO.ofExcept (Desc.ofJson? f)
      let wd ← IO.ofExcept (build d)
      let want := (f.getObjValD "tilesChecksum").getStr?.toOption.getD ""
      unless toString (checksum wd) == want do
        IO.eprintln s!"FIRST MISMATCH scene {d.scene} {d.w}x{d.h}: Lean {checksum wd} native {want}"
        return 1
      n := n + 1
  IO.println s!"PASS fixtures: {n} scenes rebuilt with identical tile checksums"
  return 0
