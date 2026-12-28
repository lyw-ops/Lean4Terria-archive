import Lean4Terria.OriginalMapExploration
import Std.Data.HashMap
/-!
Replay of the shipped-Mono `MapProbe.cs` corpus through the compiled
`Lean4Terria.OriginalMapExploration`. One `WorldMap` is carried through every op (no native
backfill); after each op the result, the touched map tile (type, light, raw `_extraData`), colours
and periodic whole-map digests are compared exactly. Lookup tables come from the corpus (they are
`MapHelper.Initialize` output = a declared input); `paintColor` and the base-option dispatch are
checked against native values. Usage: replay CORPUS
-/
open Lean4Terria.OriginalMapExploration

abbrev EF := Lean4Terria.OriginalMapExploration.Fault
abbrev M := Except EF

def toks (s : String) : Array String := ((s.splitOn " ").filter (· ≠ "")).toArray
def pI (s : String) : Int := s.toInt?.getD 0
def pN (s : String) : Nat := s.toNat?.getD 0
def i32 (s : String) : Int32 := Int32.ofInt (pI s)
def arr16 (t : Array String) : Array UInt16 := (t.extract 2 t.size).map fun s => UInt16.ofNat (pN s)
def b01 (b : Bool) : String := if b then "1" else "0"
def tileS (t : MapTile) : String := s!"Q {t.type} {t.light} {t.extraData}"

def digest (mp : WorldMap) : UInt64 := Id.run do
  let p : UInt64 := 1099511628211
  let mut h : UInt64 := 14695981039346656037
  for t in mp.tiles do
    h := (h ^^^ t.type.toUInt64) * p
    h := (h ^^^ t.light.toUInt64) * p
    h := (h ^^^ t.extraData.toUInt64) * p
  return h

def nativeName : EF → String
  | .indexOutOfRange .. => "System.IndexOutOfRangeException"
  | f => "unmapped " ++ reprStr f

def main (args : List String) : IO UInt32 := do
  let lines := (← IO.FS.lines args.head!)
  let mut lk : Lookups := default
  let mut env : Env := default
  let mut sec : Sections := default
  let mut tiles : Std.HashMap (Int32 × Int32) (Option Tile) := {}
  let mut base : Std.HashMap String Int32 := {}
  let maxX : Int32 := 120
  let maxY : Int32 := 260
  let mut mp : WorldMap ← match WorldMap.create maxX maxY with
    | .ok m => pure m
    | .error _ => do IO.println "create failed"; return 2
  let mut ops := 0
  let mut fails := 0
  let mut faults := 0
  let mut digests := 0
  let mut sweepChecked := 0
  let mut kinds : Std.HashMap String Nat := {}
  let mut i := 0
  let report (msg : String) (fails : Nat) : IO Unit := do if fails ≤ 8 then IO.println msg
  while i < lines.size do
    let l := lines[i]!
    let t := toks l
    let k := t[0]!
    i := i + 1
    if k == "TL" then lk := { lk with tileLookup := arr16 t }
    else if k == "WL" then lk := { lk with wallLookup := arr16 t }
    else if k == "SN" then lk := { lk with snowTypes := arr16 t }
    else if k == "CL" then lk := { lk with colorLookup := (t.extract 2 t.size).map fun s => UInt32.ofNat (pN s) }
    else if k == "POS" then
      let g (j : Nat) := UInt16.ofNat (pN t[j]!)
      lk := { lk with liquidPosition := g 1, skyPosition := g 2, dirtPosition := g 3, rockPosition := g 4,
                      hellPosition := g 5, wallRangeStart := g 6, wallRangeEnd := g 7 }
    else if k == "WC" then lk := { lk with wallCount := UInt16.ofNat (pN t[1]!) }
    else if k == "PC" then
      for j in [0:pN t[1]!] do
        let n := UInt32.ofNat (pN t[2 + j]!)
        if paintColor (Int32.ofNat j) != n then
          fails := fails + 1
          report s!"MISMATCH paintColor {j} native {n} lean {paintColor (Int32.ofNat j)}" fails
    else if k == "SW" then
      let ty := i32 t[3]!
      if !specialBaseOptionTypes.contains ty then
        sweepChecked := sweepChecked + 1
        if t[4]! != "0" then
          fails := fails + 1
          report s!"MISMATCH base-option default: type {ty} native {t[4]!}" fails
    else if k == "E" then
      let d (j : Nat) := Float.ofBits (UInt64.ofNat (pN t[j]!))
      env := { worldSurface := d 1, rockLayer := d 2, maxTilesY := i32 t[3]!, remixWorld := t[4]! == "1",
               generatingWorld := t[5]! == "1", showUnbreakableWall := t[6]! == "1",
               sceneArea := ⟨i32 t[7]!, i32 t[8]!, i32 t[9]!, i32 t[10]!⟩,
               sceneSnowiness := Float32.ofBits (UInt32.ofNat (pN t[11]!)) }
    else if k == "K" then
      sec := { width := i32 t[1]!, height := i32 t[2]!, loaded := (t.extract 4 t.size).map (· == "1") }
    else if k == "P" then
      let x := i32 t[1]!
      let y := i32 t[2]!
      if t[3]! == "null" then tiles := tiles.insert (x, y) none
      else
        let n (j : Nat) := pN t[j]!
        let tl : Tile := Tile.mk (UInt16.ofNat (n 3)) (UInt16.ofNat (n 4)) (UInt8.ofNat (n 5)) (UInt16.ofNat (n 6))
          (UInt8.ofNat (n 7)) (UInt8.ofNat (n 8)) (Int16.ofInt (pI t[9]!)) (Int16.ofInt (pI t[10]!))
        tiles := tiles.insert (x, y) (some tl)
    else if k == "B" then base := base.insert s!"{t[1]!} {t[2]!} {t[3]!}" (i32 t[4]!)
    else if k == "D" then
      digests := digests + 1
      if toString (digest mp) != t[1]! then
        fails := fails + 1
        report s!"MISMATCH digest #{digests} native {t[1]!} lean {digest mp}" fails
    else if k == "O" then
      ops := ops + 1
      kinds := kinds.insert t[1]! (kinds.getD t[1]! 0 + 1)
      let kind := t[1]!
      let x := i32 t[2]!
      let y := i32 t[3]!
      let r := lines[i]!
      i := i + 1
      let q := if i < lines.size && lines[i]!.startsWith "Q " then some lines[i]! else none
      if q.isSome then i := i + 1
      let tilesNow := tiles
      let baseNow := base
      let c : Callees M := {
        tileAt := fun x y =>
          if x < 0 || x ≥ maxX || y < 0 || y ≥ maxY then throw (Fault.indexOutOfRange "Tile[,]" s!"{x},{y}")
          else pure ((tilesNow.get? (x, y)).getD (some default)),
        isMushroomTree := fun x y => throw (Fault.callee "IsThisAMushroomTree" s!"no fixture {x},{y}"),
        tileBaseOption := fun x y ty _ => match baseNow.get? s!"{x} {y} {ty}" with
          | some o => pure o
          | none => throw (Fault.callee "GetTileBaseOption" s!"no native sample {x} {y} {ty}") }
      let res : M (String × WorldMap) :=
        if kind == "ul" then do
          let (b, m) ← mp.updateLighting c env lk x y (UInt8.ofNat (pN t[4]!))
          pure (b01 b, m)
        else if kind == "up" then do
          let m ← mp.update c env lk x y (UInt8.ofNat (pN t[4]!))
          pure ("-", m)
        else if kind == "q" then do
          let (b, m) ← mp.queueUpdate x y
          pure (b01 b, m)
        else if kind == "ut" then do
          let (b, m) ← mp.updateType c env lk sec x y
          pure (b01 b, m)
        else if kind == "st" then do
          let m ← mp.set x y ⟨UInt16.ofNat (pN t[4]!), UInt8.ofNat (pN t[5]!), UInt8.ofNat (pN t[6]!)⟩
          pure ("-", m)
        else if kind == "cu" then do
          let m ← mp.consumeUpdate x y
          pure ("-", m)
        else if kind == "rv" then do
          let b ← mp.isRevealed x y
          pure (b01 b, mp)
        else if kind == "col" then do
          let tl ← mp.get x y
          let p ← getMapTileXnaColor lk tl
          pure (toString p, mp)
        else if kind == "cm" then do
          let tl ← createMapTile c env lk mp x y (UInt8.ofNat (pN t[4]!)) (i32 t[5]!)
          pure (s!"{tl.type} {tl.light} {tl.extraData}", mp)
        else throw (Fault.callee "driver" s!"unknown op {kind}")
      let leanR ← match res with
        | .ok (s, m) => do
          mp := m
          pure ("R ok " ++ s)
        | .error f => pure ("R ex " ++ nativeName f)
      if leanR.startsWith "R ex" && leanR == r then faults := faults + 1
      let mut bad := ""
      if leanR != r then bad := bad ++ s!" result native[{r}] lean[{leanR}]"
      if let some qn := q then
        let ql := match mp.get (m := M) x y with | .ok tl => tileS tl | .error _ => "Q ?"
        if ql != qn then bad := bad ++ s!" tile native[{qn}] lean[{ql}]"
      if bad != "" then
        fails := fails + 1
        report s!"MISMATCH op#{ops} {l}:{bad}" fails
  IO.println s!"kinds={(kinds.toList.map fun (a, b) => s!"{a}:{b}")}"
  IO.println s!"ops={ops} mismatches={fails} nativeFaultsMatched={faults} digests={digests} baseOptionDefaultSweep={sweepChecked} baseSamples={base.size} lookups(tile={lk.tileLookup.size},wall={lk.wallLookup.size},color={lk.colorLookup.size})"
  return (if fails == 0 then 0 else 1)
