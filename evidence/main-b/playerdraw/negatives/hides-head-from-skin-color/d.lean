import Lean4Terria.OriginalPlayerArmorDraw
import Lean4Terria.OriginalPlayerDrawRuntime
import Std.Data.HashMap

/-! Replay of an ArmorProbe corpus (shipped Mono, real PlayerFrame/BoringSetup/layers) against the Lean
transcription: armor/vanity selection (`head/body/legs/wearsRobe`) and the ordered `DrawData` list of
Leggings → Torso → Head, every field compared exactly (floats by bits).
Usage: `ReplayArmor CORPUS [MAX_FAILURE_LINES]`. -/

open Lean4Terria.OriginalPlayerArmorDraw
open Lean4Terria.OriginalPlayerEquipment (Slot Equipment Loadout)

/-- `UnifiedRandom` (driver-only observer that `Main.rand` is not consumed; SetSeed/InternalSample/Sample). -/
structure URand where
  seeds : Array Int32
  inext : UInt32

def URand.ofSeed (seed : Int32) : URand := Id.run do
  let mut a : Array Int32 := Array.replicate 56 0
  let maxv : Int32 := 2147483647
  let num3 : Int32 := if seed == -2147483648 then maxv else (if seed < 0 then -seed else seed)
  let mut num2 : Int32 := 161803398 - num3
  a := a.set! 55 num2
  let mut num : Int32 := 1
  for i in [1:55] do
    let idx := (21 * i) % 55
    a := a.set! idx num
    num := num2 - num
    if num < 0 then num := num + maxv
    num2 := a[idx]!
  for _ in [1:5] do
    for j in [1:56] do
      a := a.set! j (a[j]! - a[1 + (j + 30) % 55]!)
      if a[j]! < 0 then a := a.set! j (a[j]! + maxv)
  return ⟨a, 0⟩

def URand.nextDouble (r : URand) : Float :=
  let n : UInt32 := if r.inext + 1 > 55 then 1 else r.inext + 1
  let m : UInt32 := if n + 21 > 55 then n + 21 - 55 else n + 21
  let v : Int32 := r.seeds[n.toNat]! - r.seeds[m.toNat]!
  let v := if v == 2147483647 then v - 1 else v
  let v := v + ((v >>> 31) &&& 2147483647)
  v.toFloat * 4.656612875245797E-10

def hexNat (s : String) : Nat :=
  s.foldl (fun acc c =>
    let d := if c.isDigit then c.toNat - '0'.toNat else if 'A' ≤ c ∧ c ≤ 'F' then c.toNat - 'A'.toNat + 10
      else c.toNat - 'a'.toNat + 10
    acc * 16 + d) 0
def f32h (s : String) : Float32 := Float32.ofBits (hexNat s).toUInt32
def strip (s : String) : String :=
  String.ofList ((s.toList.dropWhile (·.isWhitespace)).reverse.dropWhile (·.isWhitespace)).reverse
def int (s : String) : Int32 := (s.toInt?.getD 0).toInt32
def hex32 (f : Float32) : String :=
  let s := String.ofList (Nat.toDigits 16 f.toBits.toNat) |>.toUpper
  String.ofList (List.replicate (8 - s.length) '0') ++ s
def hex64 (n : UInt64) : String :=
  let s := String.ofList (Nat.toDigits 16 n.toNat) |>.toUpper
  String.ofList (List.replicate (16 - s.length) '0') ++ s

structure Header where
  itemSlots : Std.HashMap Nat ItemSlots := {}
  counts : Array Int32 := #[]
  bits : List (String × Array Bool) := []
  accInc : Array Int32 := #[]
  offsets : Array Vector2 := #[]
  eyelid : Std.HashMap Int32 (Int32 × Int32) := {}

def Header.table (h : Header) (n : String) : Array Bool := (h.bits.lookup n).getD #[]

def parseHeader (h : Header) (line : String) : Header :=
  match line.splitOn " " with
  | "H" :: "itemSlots" :: _ :: rest =>
    let rec go (m : Std.HashMap Nat ItemSlots) : List String → Std.HashMap Nat ItemSlots
      | t :: "E" :: more => go m more |> fun r => if t == "" then r else r
      | t :: a :: b :: c :: more => go (m.insert t.toNat! ⟨int a, int b, int c⟩) more
      | _ => m
    { h with itemSlots := go {} rest }
  | ["H", "counts", a, b, c] => { h with counts := #[int a, int b, int c] }
  | ["H", "accessoryIncompatibilityType", data] => { h with accInc := (data.splitOn ",").toArray.map int }
  | ["H", "offsetsPlayerHeadgear", data] =>
    { h with offsets := (data.splitOn ",").toArray.map fun s => match s.splitOn ":" with
        | [x, y] => ⟨f32h x, f32h y⟩ | _ => Vector2.zero }
  | ["H", "eyelid", data] =>
    { h with eyelid := (data.splitOn ",").foldl (fun m s => match s.splitOn ":" with
        | [k, w, hh] => m.insert (int k) (int w, int hh) | _ => m) {} }
  | ["H", name, bits] => { h with bits := (name, bits.toList.toArray.map (· == '1')) :: h.bits }
  | _ => h

def texName : Tex → String
  | .armorHead i => s!"ArmorHead:{i}" | .armorBody i => s!"ArmorBody:{i}" | .femaleBody i => s!"FemaleBody:{i}"
  | .armorBodyComposite i => s!"ArmorBodyComposite:{i}" | .armorLeg i => s!"ArmorLeg:{i}"
  | .players s p => s!"players:{s}:{p}" | .playerHair i => s!"PlayerHair:{i}" | .playerHairAlt i => s!"PlayerHairAlt:{i}"
  | .glowMask i => s!"GlowMask:{i}" | .extra i => s!"Extra:{i}"

def renderDD (d : DrawData) : String :=
  let sr := match d.sourceRect with | some r => s!"1;{r.x};{r.y};{r.w};{r.h}" | none => "0;0;0;0;0"
  s!"{texName d.texture};{hex32 d.position.x};{hex32 d.position.y};{sr};{d.color.r};{d.color.g};{d.color.b};{d.color.a};" ++
  s!"{hex32 d.rotation};{hex32 d.origin.x};{hex32 d.origin.y};{hex32 d.scale};{hex32 d.scale};{d.effect};{d.shader}"

def slotOf (t s f : String) : Slot := { item := t.toNat!.toUInt16, stack := s.toNat!, favorited := f == "1" }

def mkEquipment (ws : Array String) : Equipment :=
  let nl := ws[0]!.toNat!
  let slot (i : Nat) := slotOf ws[1 + 3 * i]! ws[2 + 3 * i]! ws[3 + 3 * i]!
  let armor := (List.range 20).toArray.map slot
  let loadouts := (List.range nl).toArray.map fun l =>
    ({ armor := (List.range 20).toArray.map (fun i => slot (20 + 20 * l + i)), dye := #[], hide := #[] } : Loadout)
  { armor, dye := #[], miscEquips := #[], miscDyes := #[], hideVisibleAccessory := #[], hideMisc := 0,
    extraAccessory := false, currentLoadout := 0, loadouts }

def col (ws : Array String) (i : Nat) : Color :=
  ⟨ws[i]!.toNat!.toUInt8, ws[i+1]!.toNat!.toUInt8, ws[i+2]!.toNat!.toUInt8, ws[i+3]!.toNat!.toUInt8⟩
def rect (ws : Array String) (i : Nat) : Rect := ⟨int ws[i]!, int ws[i+1]!, int ws[i+2]!, int ws[i+3]!⟩
def vec (ws : Array String) (i : Nat) : Vector2 := ⟨f32h ws[i]!, f32h ws[i+1]!⟩

/-- Player snapshot after native `PlayerFrame` (pose and appearance inputs); `head/body/legs/wearsRobe`
are what native selection produced (compared with `selectArmor`, not fed in). -/
def mkPlayer (ws : Array String) : Player × (Int32 × Int32 × Int32 × Bool) :=
  let p : Player := {
    position := vec ws 0, width := int ws[2]!, height := int ws[3]!, direction := int ws[4]!, gravDir := f32h ws[5]!,
    skinVariant := int ws[6]!, hair := int ws[7]!, cHead := int ws[11]!, cBody := int ws[12]!, cLegs := int ws[13]!,
    invis := ws[15]! == "1", dead := ws[16]! == "1", bodyFrame := rect ws 17, legFrame := rect ws 21,
    bodyPosition := vec ws 25, legPosition := vec ws 27, headPosition := vec ws 29,
    bodyRotation := f32h ws[31]!, legRotation := f32h ws[32]!, headRotation := f32h ws[33]!,
    immuneAlpha := int ws[34]!, shimmerTransparency := f32h ws[35]!, hairDye := ws[36]!.toNat!.toUInt8,
    skinDyePacked := int ws[37]!, hairColor := col ws 38, skinColor := col ws 42, eyeColor := col ws 46,
    shirtColor := col ws 50, underShirtColor := col ws 54, pantsColor := col ws 58, shoeColor := col ws 62,
    eyeFrameToShow := int ws[66]!, shoe := int ws[67]!, face := int ws[68]!, faceHead := int ws[69]!,
    faceMask := int ws[70]!, beard := int ws[71]!, front := int ws[72]!, handon := int ws[73]!, handoff := int ws[74]!,
    coat := int ws[75]! }
  (p, (int ws[8]!, int ws[9]!, int ws[10]!, ws[14]! == "1"))

/-- main B: the Context is `Lean4Terria.OriginalPlayerDrawRuntime.context` (generated native tables). Only what the probe itself
substituted is taken from the case: light samples, GlobalBrightness, gameMenu, and the stand-in eyelid asset sizes.
The header tables of the corpus are checked equal to the generated ones (`checkTables`). -/
def mkContext (h : Header) (screen : Vector2) (bright : Float32) (menu : Bool) (lights : List ((Int32 × Int32) × Vector3)) : Context :=
  let rt := Lean4Terria.OriginalLightingRuntime.create 0 0 0 ⟨0, 99, none⟩ (Lean4Terria.UnifiedRandom.seed 0)
  { Lean4Terria.OriginalPlayerDrawRuntime.context rt screen (fun s => h.eyelid.get? s) with
    globalBrightness := bright, gameMenu := menu,
    light := fun x y => ((lights.find? (·.1 == (x, y))).map (·.2)).getD ⟨-1, -1, -1⟩ }

def checkTables (h : Header) : Except String Unit := do
  let (a, b, c) := Lean4Terria.OriginalPlayerDrawRuntime.Tables.counts
  unless h.counts == #[a, b, c] do throw "counts"
  for n in ["usesNewFramingCode", "useSkinColor", "hidesHead", "facePreventHairDraw", "maleVariant", "dualEquipArmor"] do
    let mine := match n with
      | "usesNewFramingCode" => Lean4Terria.OriginalPlayerDrawRuntime.Tables.usesNewFramingCode
      | "useSkinColor" => Lean4Terria.OriginalPlayerDrawRuntime.Tables.useSkinColor
      | "hidesHead" => Lean4Terria.OriginalPlayerDrawRuntime.Tables.hidesHead
      | "facePreventHairDraw" => Lean4Terria.OriginalPlayerDrawRuntime.Tables.facePreventHairDraw
      | "maleVariant" => Lean4Terria.OriginalPlayerDrawRuntime.Tables.maleVariant
      | _ => Lean4Terria.OriginalPlayerDrawRuntime.Tables.dualEquipArmor
    unless h.table n == mine do throw n
  unless h.accInc == Lean4Terria.OriginalPlayerDrawRuntime.Tables.accessoryIncompatibilityType do throw "accessoryIncompatibilityType"
  unless (h.offsets.map fun v => (v.x.toBits, v.y.toBits)) == Lean4Terria.OriginalPlayerDrawRuntime.Tables.offsetsPlayerHeadgearBits do throw "offsets"
  for (t, s) in h.itemSlots.toList do
    let some m := Lean4Terria.OriginalPlayerDrawRuntime.itemSlots? t.toUInt16 | throw s!"item {t} unknown in generated table"
    unless (m.headSlot, m.bodySlot, m.legSlot) == (s.headSlot, s.bodySlot, s.legSlot) do throw s!"item {t}"

def oosName : OutOfScope → String
  | .guard n => n | .runtimeDependentConversion => "runtime-dependent conversion" | .indexOutOfRange t => s!"index {t}"

inductive Verdict | pass | fail (detail : String) | outOfScope (why : String) | nativeError (e : String)

def judge (h : Header) (line : String) : String × Verdict :=
  let parts := (line.splitOn " | ").toArray
  let head := (parts[0]!.splitOn " ").toArray
  let family := head[2]!
  let native := parts[5]!
  if !native.startsWith "ok " then (family, .nativeError native) else
  let e := mkEquipment (parts[1]!.splitOn " ").toArray
  let (p, (nh, nb, nl, nr)) := mkPlayer (parts[2]!.splitOn " ").toArray
  let g := (parts[3]!.splitOn " ").toArray
  let lw := (parts[4]!.splitOn " ").toArray
  let rec lights (i : Nat) (fuel : Nat) : List ((Int32 × Int32) × Vector3) :=
    match fuel with
    | 0 => []
    | f + 1 => if i + 4 < lw.size then ((int lw[i]!, int lw[i+1]!), ⟨f32h lw[i+2]!, f32h lw[i+3]!, f32h lw[i+4]!⟩) :: lights (i + 5) f else []
  let c := mkContext h (vec g 0) (f32h g[5]!) (g[7]! == "1") (lights 1 lw.size)
  let randAfter := strip parts[6]!
  let expectRand := hex64 (URand.ofSeed (int g[6]!)).nextDouble.toBits
  -- `direct-body`: the probe overrides `body` after PlayerFrame (old-framing ids no item reaches), so the
  -- native ids are fed in and only BoringSetup + layers are compared.
  let run : Except OutOfScope DrawResult :=
    if family == "direct-body" || family == "direct-head" then do
      let p := { p with head := nh, body := nb, legs := nl, wearsRobe := nr }
      let (d, p) ← boringSetup c p (vec g 2) (f32h g[4]!)
      let male ← c.male p
      pure { player := p, drawSet := d, leggings := ← drawLeggings c d p, torso := ← drawTorso c d p male,
             head := ← drawHead c d p }
    else Lean4Terria.OriginalPlayerDrawRuntime.drawArmor c e p (vec g 2) (f32h g[4]!)
  match run with
  | .error o => (family, .outOfScope (oosName o))
  | .ok r =>
    let sel := (r.player.head, r.player.body, r.player.legs, r.player.wearsRobe)
    if sel != (nh, nb, nl, nr) then (family, .fail s!"selection lean {repr sel} native {repr (nh, nb, nl, nr)}") else
    let n1 := r.leggings.size
    let n2 := n1 + r.torso.size
    let n3 := n2 + r.head.size
    let all := r.leggings ++ r.torso ++ r.head
    let leanOut := s!"ok {n1},{n2},{n3} {n3}" ++ (all.foldl (fun acc d => acc ++ " " ++ renderDD d) "")
    if strip leanOut != strip native then (family, .fail s!"\n  native {native.take 700}\n  lean   {leanOut.take 700}")
    else if randAfter != expectRand then (family, .fail s!"Main.rand consumed: native next {randAfter} fresh {expectRand}")
    else (family, .pass)

def main (args : List String) : IO UInt32 := do
  let lines ← IO.FS.lines args.head!
  let maxShow := (args.getD 1 "20").toNat!
  let mut h : Header := {}
  let mut stats : Std.HashMap String (Nat × Nat × Nat × Nat) := {}
  let mut reasons : Std.HashMap String Nat := {}
  let mut shown := 0
  let mut tablesChecked := false
  for line in lines do
    if line.startsWith "H " then h := parseHeader h line
    else if line.startsWith "C " then
      if !tablesChecked then
        match checkTables h with
        | .ok () => IO.println "generated tables == corpus header tables"
        | .error e => IO.println s!"TABLE MISMATCH {e}"; return 1
        tablesChecked := true
      let (fam, v) := judge h line
      let (a, b, o, n) := stats.getD fam (0, 0, 0, 0)
      match v with
      | .pass => stats := stats.insert fam (a + 1, b, o, n)
      | .fail d =>
        stats := stats.insert fam (a, b + 1, o, n)
        if shown < maxShow then shown := shown + 1; IO.println s!"FAIL {line.take 60}: {d}"
      | .outOfScope w =>
        stats := stats.insert fam (a, b, o + 1, n); reasons := reasons.insert w (reasons.getD w 0 + 1)
      | .nativeError e =>
        stats := stats.insert fam (a, b, o, n + 1); reasons := reasons.insert ("native " ++ e.take 60) (reasons.getD ("native " ++ e.take 60) 0 + 1)
  let mut fails := 0
  let mut total := 0
  for (k, (a, b, o, n)) in stats.toList.mergeSort (fun x y => x.1 ≤ y.1) do
    IO.println s!"{k}: pass {a} fail {b} outOfScope {o} nativeError {n}"
    fails := fails + b; total := total + a + b + o + n
  for (k, n) in reasons.toList.mergeSort (fun x y => x.1 ≤ y.1) do IO.println s!"  reason {k}: {n}"
  IO.println s!"TOTAL {total} cases, {fails} failures"
  return if fails == 0 then 0 else 1
