import Lean.Data.Json
import Lean4Terria.OriginalYourLeaf   -- the formal module(s)

/-! leafkit replay driver skeleton. Usage: `replay corpus.ndjson[.gz]...` (one corpus per run in leaf.json "replay").
Protocol (leafkit relies on it):
* exit 0 and print ONE deterministic `PASS ...` line per corpus (counts only: no paths, times or hashes);
* on the first difference print `FIRST MISMATCH record <i>: <field> Lean <x> native <y>; input <json>` to stderr, exit 1;
* if the port refuses cases (out of scope), say so in the PASS line: `refused <n> of <m>` (verify surfaces it);
* compare EVERY observed field; floats as bit patterns (`Float32.ofBits` / `toBits`); a native `throws` record must
  be modelled, never skipped. -/
open Lean

def num (j : Json) (k : String) : Int := (j.getObjValD k).getInt?.toOption.getD 0
def f32 (j : Json) (k : String) : Float32 := Float32.ofBits (num j k).toNat.toUInt32

/-- Recompute one probe record; return a counter label, or `throw` the first differing field. -/
def checkOne (rec : Json) : Except String String := do
  let input := rec.getObjValD "in"
  let out := rec.getObjValD "out"
  if out.isNull then throw "native threw"
  let _ := input
  -- let r := yourPort (num input "x") ...
  -- unless r == num out "r" do throw s!"r Lean {r} native {num out "r"}"
  return "cases"

/-- Lines of a corpus file. A `.gz` corpus (how leafkit stores them) is streamed through `/usr/bin/gzip -dc`;
a failed decompression is an error, never a short corpus. -/
def corpusLines (path : String) : IO (Array String) := do
  unless path.endsWith ".gz" do return (← IO.FS.lines path)
  let child ← IO.Process.spawn { cmd := "/usr/bin/gzip", args := #["-dc", "--", path], stdin := .null, stdout := .piped }
  let mut out : Array String := #[]
  repeat
    let l ← child.stdout.getLine
    if l.isEmpty then break
    out := out.push ((l.replace "\n" "").replace "\r" "")
  let rc ← child.wait
  unless rc == 0 do throw (IO.userError s!"gzip -dc {path} exited {rc}")
  return out

def main (args : List String) : IO UInt32 := do
  for path in args do
    let mut counts : Std.HashMap String Nat := {}
    for line in (← corpusLines path) do
      if line.all Char.isWhitespace then continue
      let rec ← IO.ofExcept (Json.parse line)
      match checkOne rec with
      | .ok k => counts := counts.insert k (counts.getD k 0 + 1)
      | .error e =>
        IO.eprintln s!"FIRST MISMATCH record {num rec "i"}: {e}; input {(rec.getObjValD "in").compress}"
        return 1
    let parts := (counts.toList.map fun (k, n) => s!"{k} {n}").toArray.qsort (· < ·)
    IO.println s!"PASS {String.intercalate ", " parts.toList}"
  return 0
