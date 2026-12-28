import Lean.Data.Json
import LeafkitExample.Utils

/-! leafkit replay driver for the example leaf. Usage: `replay corpus.ndjson[.gz]...`
Reads every probe record `{"i","in","out"|"throws"}`, recomputes it with the Lean port and compares field by field.
Prints one deterministic `PASS ...` line per corpus; on the first difference prints `FIRST MISMATCH ...` to stderr
and exits 1. Floats are compared as bit patterns, except that any two NaNs are equal (the NaN payload is the CPU's
default NaN: 0x7fc00000 on arm64, 0xffc00000 on x86_64, not game semantics). -/
open Lean LeafkitExample.Utils

def num (j : Json) (k : String) : Int := (j.getObjValD k).getInt?.toOption.getD 0
def f32 (j : Json) (k : String) : Float32 := Float32.ofBits (num j k).toNat.toUInt32
def i32 (j : Json) (k : String) : Int32 := Int32.ofInt (num j k)
def sameF (a : Float32) (bits : Int) : Bool :=
  let b := Float32.ofBits bits.toNat.toUInt32
  (a.isNaN && b.isNaN) || a.toBits == bits.toNat.toUInt32

def checkOne (rec : Json) : Except String String := do
  let input := rec.getObjValD "in"
  let out := rec.getObjValD "out"
  if out.isNull then throw "native threw; Lean port has no throwing path"
  let m := (input.getObjValD "m").getStr?.toOption.getD ""
  let r := num out "r"
  match m with
  | "clampInt" =>
    let v := clampInt (i32 input "v") (i32 input "lo") (i32 input "hi")
    unless v.toInt == r do throw s!"clampInt Lean {v.toInt} native {r}"
  | "clampSingle" =>
    let v := clampSingle (f32 input "v") (f32 input "lo") (f32 input "hi")
    unless sameF v r do throw s!"clampSingle Lean {v.toBits} native {r}"
  | "lerp" =>
    let c := (input.getObjValD "c").getBool?.toOption.getD false
    let v := getLerpValue (f32 input "from") (f32 input "to") (f32 input "t") c
    unless sameF v r do throw s!"lerp Lean {v.toBits} native {r}"
  | other => throw s!"unknown method {other}"
  return m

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
    let mut nan := 0
    for line in (← corpusLines path) do
      if line.all Char.isWhitespace then continue
      let rec ← IO.ofExcept (Json.parse line)
      match checkOne rec with
      | .ok m =>
        counts := counts.insert m (counts.getD m 0 + 1)
        if (Float32.ofBits (num (rec.getObjValD "out") "r").toNat.toUInt32).isNaN && m != "clampInt" then nan := nan + 1
      | .error e =>
        IO.eprintln s!"FIRST MISMATCH record {num rec "i"}: {e}; input {(rec.getObjValD "in").compress}"
        return 1
    let total := counts.fold (fun a _ n => a + n) 0
    let parts := ["clampInt", "clampSingle", "lerp"].map fun m => s!"{m} {counts.getD m 0}"
    IO.println s!"PASS {String.intercalate ", " parts} (total {total}, NaN results {nan})"
  return 0
