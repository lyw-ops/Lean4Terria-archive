import Lean4Terria.OriginalLightMap

/-!
Replays a native `LightProbe` corpus (`LMAPCAP2`) against `Lean4Terria.OriginalLightMap` and
compares every output and every field / channel bit of the whole native state after every op.
Exit code 0 only when there is no mismatch.   `ReplayLightMap corpus.bin`
-/
open Lean4Terria.OriginalLightMap

structure Rd where
  data : ByteArray
  pos : Nat := 0

abbrev P := StateT Rd (ExceptT String IO)

def u8 : P UInt8 := do
  let r ← get
  if h : r.pos < r.data.size then set { r with pos := r.pos + 1 }; return r.data[r.pos]
  else throw "truncated corpus"
def u16 : P UInt16 := do let a ← u8; let b ← u8; return a.toUInt16 ||| (b.toUInt16 <<< 8)
def u32 : P UInt32 := do
  let a ← u8; let b ← u8; let c ← u8; let d ← u8
  return a.toUInt32 ||| (b.toUInt32 <<< 8) ||| (c.toUInt32 <<< 16) ||| (d.toUInt32 <<< 24)
def u64 : P UInt64 := do let a ← u32; let b ← u32; return a.toUInt64 ||| (b.toUInt64 <<< 32)
def i32 : P Int32 := do return (← u32).toInt32
def f32 : P Float32 := do return Float32.ofBits (← u32)
def v3 : P Vector3 := do return ⟨← f32, ← f32, ← f32⟩
def rect : P Rectangle := do return ⟨← i32, ← i32, ← i32, ← i32⟩
def str : P String := do
  let n ← u16
  let mut b := ByteArray.empty
  for _ in [0:n.toNat] do b := b.push (← u8)
  return String.fromUTF8! b

structure Stats where
  checks : Nat := 0
  mismatches : Nat := 0
  ops : Nat := 0
  faults : Nat := 0
  rng : Nat := 0
  scenario : String := ""
  shown : Nat := 0
deriving Inhabited

initialize statsRef : IO.Ref Stats ← IO.mkRef {}

def check (ok : Bool) (what : Unit → String) : P Unit := do
  statsRef.modify fun s => { s with checks := s.checks + 1 }
  if !ok then
    let s ← statsRef.get
    statsRef.set { s with mismatches := s.mismatches + 1, shown := s.shown + 1 }
    if s.shown < 40 then IO.eprintln s!"MISMATCH [{s.scenario}] {what ()}"

def hexBits (v : Vector3) : String := s!"({v.x.toBits},{v.y.toBits},{v.z.toBits})"
def checkV (a b : Vector3) (what : String) : P Unit :=
  check (a.bitEq b) fun _ => s!"{what}: lean {hexBits a} native {hexBits b}"
def checkF (a b : Float32) (what : String) : P Unit :=
  check (a.toBits == b.toBits) fun _ => s!"{what}: lean {a.toBits} native {b.toBits}"

/-- Read a native map-state record into the mirror of that slot. -/
def readMap (prev : LightMap) : P LightMap := do
  let tag ← u8
  if tag != 'M'.toNat.toUInt8 then throw s!"expected map state, got {tag}"
  let pad ← i32; let w ← i32; let h ← i32
  let air ← f32; let solid ← f32; let cracked ← f32
  let water ← v3; let honey ← v3
  let seed ← u64
  let clen := (← u32).toNat; let mlen := (← u32).toNat
  let full := (← u8) == 1
  let mut colors := if full then Array.replicate clen Vector3.zero else prev.colors
  let mut mask := if full then Array.replicate mlen (0 : UInt8) else prev.mask
  let cell (colors : Array Vector3) (mask : Array UInt8) (i : Nat) : P (Array Vector3 × Array UInt8) := do
    let c ← v3
    let mask ← if i < mlen then do pure (mask.set! i (← u8)) else pure mask
    return (colors.set! i c, mask)
  if full then
    for i in [0:clen] do (colors, mask) ← cell colors mask i
  else
    let n := (← u32).toNat
    for _ in [0:n] do
      let i := (← u32).toNat
      (colors, mask) ← cell colors mask i
  return { nonVisiblePadding := pad, width := w, height := h, colors, mask,
           lightDecayThroughAir := air, lightDecayThroughSolid := solid, lightDecayThroughCrackedBrick := cracked,
           lightDecayThroughWater := water, lightDecayThroughHoney := honey, random := ⟨seed⟩ }

def compareMap (slot : String) (l n : LightMap) : P Unit := do
  check (l.nonVisiblePadding == n.nonVisiblePadding) fun _ => s!"{slot}.NonVisiblePadding {l.nonVisiblePadding} vs {n.nonVisiblePadding}"
  check (l.width == n.width) fun _ => s!"{slot}.Width {l.width} vs {n.width}"
  check (l.height == n.height) fun _ => s!"{slot}.Height {l.height} vs {n.height}"
  checkF l.lightDecayThroughAir n.lightDecayThroughAir s!"{slot}.LightDecayThroughAir"
  checkF l.lightDecayThroughSolid n.lightDecayThroughSolid s!"{slot}.LightDecayThroughSolid"
  checkF l.lightDecayThroughCrackedBrick n.lightDecayThroughCrackedBrick s!"{slot}.LightDecayThroughCrackedBrick"
  checkV l.lightDecayThroughWater n.lightDecayThroughWater s!"{slot}.LightDecayThroughWater"
  checkV l.lightDecayThroughHoney n.lightDecayThroughHoney s!"{slot}.LightDecayThroughHoney"
  check (l.random.seed == n.random.seed) fun _ => s!"{slot}._random {l.random.seed} vs {n.random.seed}"
  check (l.colors.size == n.colors.size) fun _ => s!"{slot}._colors.Length {l.colors.size} vs {n.colors.size}"
  check (l.mask.size == n.mask.size) fun _ => s!"{slot}._mask.Length {l.mask.size} vs {n.mask.size}"
  if l.colors.size == n.colors.size && l.mask.size == n.mask.size then
    -- one check per channel bit pattern and per mask byte, reported individually on failure
    let mut bad := 0
    for i in [0:n.colors.size] do
      let a := l.colors[i]!; let b := n.colors[i]!
      if a.x.toBits != b.x.toBits then bad := bad + 1; if bad ≤ 3 then check false fun _ => s!"{slot}._colors[{i}].X lean {a.x.toBits} native {b.x.toBits}"
      if a.y.toBits != b.y.toBits then bad := bad + 1; if bad ≤ 3 then check false fun _ => s!"{slot}._colors[{i}].Y lean {a.y.toBits} native {b.y.toBits}"
      if a.z.toBits != b.z.toBits then bad := bad + 1; if bad ≤ 3 then check false fun _ => s!"{slot}._colors[{i}].Z lean {a.z.toBits} native {b.z.toBits}"
    for i in [0:n.mask.size] do
      if l.mask[i]! != n.mask[i]! then bad := bad + 1; if bad ≤ 3 then check false fun _ => s!"{slot}._mask[{i}] lean {l.mask[i]!} native {n.mask[i]!}"
    statsRef.modify fun s => { s with checks := s.checks + 3 * n.colors.size + n.mask.size,
                                      mismatches := s.mismatches + (if bad > 3 then bad - 3 else 0) }

/-- Native status: `none` = ok, `some type` = exception type name. -/
def status : P (Option String) := do
  if (← u8) == 0 then return none else return some (← str)

def faultMatches (f : Fault) (native : String) : Bool :=
  match f with
  | .indexOutOfRange .. => native == "System.IndexOutOfRangeException"
  | .negativeParallelRange _ => native == "System.ArgumentOutOfRangeException"
  | _ => false

def okEq (r : Except Fault UInt32) (v : UInt32) : Bool := match r with | .ok a => a == v | .error _ => false

def faultName : Fault → String
  | .indexOutOfRange a i n => s!"indexOutOfRange {a} {i} {n}"
  | .negativeParallelRange c => s!"negativeParallelRange {c}"
  | .scheduleDependent p h => s!"scheduleDependent {p} {h}"
  | .nonTerminating => "nonTerminating"
  | .runtimeDependentConversion v => s!"runtimeDependentConversion {v.toBits}"

/-- Compare a Lean result with the native status. Returns the Lean value when both succeeded. -/
def settle {α} (code : UInt8) (r : Except Fault α) (st : Option String) : P (Option α) := do
  statsRef.modify fun s => { s with ops := s.ops + 1 }
  match r, st with
  | .ok a, none => return some a
  | .error f, some t =>
    statsRef.modify fun s => { s with faults := s.faults + 1 }
    check (faultMatches f t) fun _ => s!"op {code}: lean fault {faultName f} vs native {t}"
    return none
  | .ok _, some t => check false (fun _ => s!"op {code}: lean succeeded, native threw {t}"); return none
  | .error f, none => check false (fun _ => s!"op {code}: lean fault {faultName f}, native succeeded"); return none

/-! ## FastRandom records -/

def rngRecord : P Unit := do
  statsRef.modify fun s => { s with rng := s.rng + 1 }
  let op ← u8
  let seed ← u64
  let r : FastRandom := ⟨seed⟩
  match op with
  | 1 => let b ← i32; let v ← i32; let after ← u64
         let (lv, lr) := r.nextBits b
         check (lv == v && lr.seed == after) fun _ => s!"NextBits({b}) seed {seed}: lean {lv},{lr.seed} native {v},{after}"
  | 2 => let mx ← i32; let v ← i32; let after ← u64
         let (lv, lr) := r.next mx
         check (lv == v && lr.seed == after) fun _ => s!"Next({mx}) seed {seed}: lean {lv},{lr.seed} native {v},{after}"
  | 3 => let lo ← i32; let hi ← i32; let v ← i32; let after ← u64
         let (lv, lr) := r.nextRange lo hi
         check (lv == v && lr.seed == after) fun _ => s!"Next({lo},{hi}) seed {seed}: lean {lv},{lr.seed} native {v},{after}"
  | 4 => let v ← u32; let after ← u64
         let (lv, lr) := r.nextFloat
         check (lv.toBits == v && lr.seed == after) fun _ => s!"NextFloat seed {seed}: lean {lv.toBits} native {v}"
  | 5 => let v ← u64; let after ← u64
         let (lv, lr) := r.nextDouble
         check (lv.toBits == v && lr.seed == after) fun _ => s!"NextDouble seed {seed}: lean {lv.toBits} native {v}"
  | 6 => let after ← u64
         check (r.nextSeed.seed == after) fun _ => s!"NextSeed seed {seed}"
  | 7 => let m ← u64; let o ← u64; let after ← u64
         check ((r.withModifier m).seed == o && after == seed) fun _ => s!"WithModifier({m}) seed {seed}: lean {(r.withModifier m).seed} native {o}"
  | 8 => let x ← i32; let y ← i32; let o ← u64; let after ← u64
         check ((r.withModifierXY x y).seed == o && after == seed) fun _ => s!"WithModifier({x},{y}) seed {seed}: lean {(r.withModifierXY x y).seed} native {o}"
  | 9 => let i ← i32; let o ← u64
         check ((FastRandom.ofInt32 i).seed == o) fun _ => s!".ctor(int {i}): lean {(FastRandom.ofInt32 i).seed} native {o}"
  | _ => throw s!"unknown rng op {op}"

/-! ## Map / engine ops -/

structure World where
  lean : LightMap := default
  native : LightMap := default
  eLean : Engine := default
  eNative : Engine := default

def readList : P (Array PerFrameLight) := do
  let n := (← i32).toInt.toNat
  let mut a := #[]
  for _ in [0:n] do a := a.push ⟨← i32, ← i32, ← v3⟩
  return a

def readEngine (prev : Engine) : P Engine := do
  let tag ← u8
  if tag != 'E'.toNat.toUInt8 then throw s!"expected engine state, got {tag}"
  let swap ← u32
  let cur ← readList
  let old ← readList
  let aa ← rect; let wa ← rect; let st ← i32
  let am ← readMap prev.activeLightMap
  let wm ← readMap prev.workingLightMap
  return { perFrameLightSwapUpdateCount := swap, perFrameLights := cur, oldPerFrameLights := old,
           activeProcessedArea := aa, workingProcessedArea := wa, state := st,
           activeLightMap := am, workingLightMap := wm }

def listEq (a b : Array PerFrameLight) : Bool :=
  a.size == b.size && (a.zip b).all fun (p, q) => p.x == q.x && p.y == q.y && p.color.bitEq q.color

def compareEngine (l n : Engine) : P Unit := do
  check (l.perFrameLightSwapUpdateCount == n.perFrameLightSwapUpdateCount) fun _ => s!"_perFrameLightSwapUpdateCount {l.perFrameLightSwapUpdateCount} vs {n.perFrameLightSwapUpdateCount}"
  check (listEq l.perFrameLights n.perFrameLights) fun _ => s!"_perFrameLights {l.perFrameLights.size} vs {n.perFrameLights.size}"
  check (listEq l.oldPerFrameLights n.oldPerFrameLights) fun _ => s!"_oldPerFrameLights {l.oldPerFrameLights.size} vs {n.oldPerFrameLights.size}"
  check (l.activeProcessedArea == n.activeProcessedArea) fun _ => s!"_activeProcessedArea {repr l.activeProcessedArea} vs {repr n.activeProcessedArea}"
  check (l.workingProcessedArea == n.workingProcessedArea) fun _ => s!"_workingProcessedArea {repr l.workingProcessedArea} vs {repr n.workingProcessedArea}"
  check (l.state == n.state) fun _ => s!"_state {l.state} vs {n.state}"
  compareMap "active" l.activeLightMap n.activeLightMap
  compareMap "working" l.workingLightMap n.workingLightMap

def decayInputs : P DecayInputs := do
  let ws ← i32; let f ← u8; let air ← f32; let sol ← f32
  return { waterStyle := ws, nightVision := f &&& 1 != 0, blind := f &&& 2 != 0, blackout := f &&& 4 != 0,
           headcovered := f &&& 8 != 0, airLightDecay := air, solidLightDecay := sol }

/-- The null-world `ProcessScan`: map half, then `ExportTo`'s null branch for every tile of the
inflated area, columns `[Left, Right)` then rows `[Top, Bottom)`. -/
def scanNullWorld (e : Engine) (area : Rectangle) : Except Fault Engine := do
  let mut e := e.beginScan area
  let a := e.workingProcessedArea
  for i in [0:a.width.toInt.toNat] do
    for j in [0:a.height.toInt.toNat] do
      e ← e.exportNullCell (a.x + Int32.ofNat i) (a.y + Int32.ofNat j)
  return e

def fillOps (m : LightMap) (n : Nat) : P (Except Fault LightMap) := do
  let mut m := m
  let mut fault : Option Fault := none
  for _ in [0:n] do
    let x ← i32; let y ← i32; let f ← u8
    let c ← if f &&& 1 != 0 then some <$> v3 else pure none
    let k ← if f &&& 2 != 0 then some <$> u8 else pure none
    if fault.isNone then
      if let some c := c then
        match m.set x y c with | .ok m' => m := m' | .error e => fault := some e
    if fault.isNone then
      if let some k := k then
        match m.setMaskAt x y k with | .ok m' => m := m' | .error e => fault := some e
  return match fault with | some e => .error e | none => .ok m

def mapOp (w : World) (code : UInt8) : P World := do
  match code with
  | 1 => -- .ctor
    discard u8
    let n ← readMap default
    let l := LightMap.create n.random
    compareMap "new" l n
    return { w with lean := l, native := n }
  | 20 =>
    discard u8
    let n ← readEngine default
    let l := Engine.create n.activeLightMap.random n.workingLightMap.random
    compareEngine l n
    return { w with eLean := l, eNative := n }
  | _ =>
  if code < 20 then
    -- map ops: args, status, outputs, state
    let (r, outs) ← (match code with
      | 2 => do let a ← i32; let b ← i32; pure (Except.ok (w.lean.setSize a b), none)
      | 3 => do let p ← i32; pure (Except.ok { w.lean with nonVisiblePadding := p }, none)
      | 4 => do let x ← i32; let y ← i32; let v ← v3; pure (w.lean.set x y v, none)
      | 5 => do let x ← i32; let y ← i32; let k ← u8; pure (w.lean.setMaskAt x y k, none)
      | 6 => do let x ← i32; let y ← i32; pure (Except.ok w.lean, some (0, x, y))
      | 7 => do let x ← i32; let y ← i32; pure (Except.ok w.lean, some (1, x, y))
      | 8 => pure (Except.ok w.lean.clear, none)
      | 9 => pure (w.lean.blur, none)
      | 10 => pure (w.lean.blurSingleTask, none)
      | 11 => do
        let air ← f32; let sol ← f32; let cr ← f32; let wa ← v3; let ho ← v3
        pure (Except.ok { w.lean with lightDecayThroughAir := air, lightDecayThroughSolid := sol,
                                      lightDecayThroughCrackedBrick := cr, lightDecayThroughWater := wa,
                                      lightDecayThroughHoney := ho }, none)
      | 12 => do let s ← u64; pure (Except.ok { w.lean with random := ⟨s⟩ }, none)
      | 13 => do let n := (← i32).toInt.toNat; pure (← fillOps w.lean n, none)
      | c => throw s!"unknown map op {c}" : P (Except Fault LightMap × Option (Nat × Int32 × Int32)))
    let st ← status
    -- outputs of the getters
    let r ← match outs, st with
      | some (0, x, y), none => do
        let a ← v3; let b ← v3
        match w.lean.get x y with
        | .ok v => checkV v a s!"get_Item({x},{y})"; checkV v b s!"GetLight({x},{y})"; pure r
        | .error f => pure (.error f)
      | some (1, x, y), none => do
        let k ← u8
        match w.lean.getMask x y with
        | .ok v => check (v == k) (fun _ => s!"GetMask({x},{y}) {v} vs {k}"); pure r
        | .error f => pure (.error f)
      | some (0, x, y), some _ => pure (match w.lean.get x y with | .ok _ => r | .error f => .error f)
      | some (_, x, y), some _ => pure (match w.lean.getMask x y with | .ok _ => r | .error f => .error f)
      | _, _ => pure r
    let res ← settle code r st
    let n ← readMap w.native
    match res with
    | some l => compareMap s!"op{code}" l n; return { w with lean := l, native := n }
    | none => return { w with lean := n, native := n }  -- resynchronise after a fault
  else
    let e := w.eLean
    let (r, getAt, lcol) ← (match code with
      | 21 => do let x ← i32; let y ← i32; let c ← v3; pure (Except.ok (e.addLight x y c), none, none)
      | 22 => do let a ← rect; pure (scanNullWorld e a, none, none)
      | 23 => do let d ← decayInputs; pure (Except.ok { e with workingLightMap := updateLightDecay e.workingLightMap d }, none, none)
      | 24 => do let c ← u32; let cap := (← u8) == 1; pure (e.applyPerFrameLights c cap, none, none)
      | 25 => do let d ← decayInputs; let c ← u32; let cap := (← u8) == 1; pure (e.processBlur d c cap, none, none)
      | 26 => pure (Except.ok e.present, none, none)
      | 27 => do let x ← i32; let y ← i32; pure (Except.ok e, some (x, y), none)
      | 28 => pure (Except.ok e.incrementState, none, none)
      | 29 => pure (Except.ok e.clear, none, none)
      | 30 => pure (Except.ok e, none, none) -- Rebuild: fresh Guid seeds, built after the state is read
      | 31 => do let x ← i32; let y ← i32; let menu := (← u8) == 1; let gb ← f32; let tint ← u32
                 pure (Except.ok e, none, some (x, y, menu, gb, tint))
      | 32 => do let a ← rect; pure (Except.ok { e with workingProcessedArea := a }, none, none)
      | c => throw s!"unknown engine op {c}" : P (Except Fault Engine × Option (Int32 × Int32) × Option (Int32 × Int32 × Bool × Float32 × UInt32)))
    let st ← status
    let mut r := r
    if st.isNone then
      if let some (x, y) := getAt then
        let v ← v3
        match e.getColor x y with
        | .ok c => checkV c v s!"LightingEngine.GetColor({x},{y})"
        | .error f => r := .error f
      if let some (x, y, menu, gb, tint) := lcol then
        let o1 ← u32; let o2 ← u32; let o3 ← u32; let o4 ← u32
        match e.getColor x y with
        | .error f => r := .error f
        | .ok c =>
          let shw (r : Except Fault UInt32) := match r with | .ok v => toString v | .error f => faultName f
          let l1 := lightingGetColor menu gb c
          let l2 := lightingGetColorTinted menu c tint
          let l4 := lightingGetColorPoint menu gb c
          check (okEq l1 o1) fun _ => s!"Lighting.GetColor({x},{y}) lean {shw l1} native {o1}"
          check (okEq l2 o2) fun _ => s!"Lighting.GetColor({x},{y},Color) lean {shw l2} native {o2}"
          check (okEq l2 o3) fun _ => s!"Lighting.GetColor(Point,Color) lean {shw l2} native {o3}"
          check (okEq l4 o4) fun _ => s!"Lighting.GetColor(Point) lean {shw l4} native {o4}"
    let res ← settle code r st
    let n ← readEngine w.eNative
    match res with
    | some l =>
      let l := if code == 30 then l.rebuild n.activeLightMap.random n.workingLightMap.random else l
      compareEngine l n
      return { w with eLean := l, eNative := n }
    | none => return { w with eLean := n, eNative := n }

def run : P Unit := do
  let magic ← (List.range 8).mapM fun _ => u8
  if String.fromUTF8! (ByteArray.mk magic.toArray) != "LMAPCAP2" then throw "bad magic"
  let procs ← u32
  IO.println s!"native ProcessorCount {procs}"
  let mut w : World := {}
  repeat
    let tag ← u8
    if tag == 'Z'.toNat.toUInt8 then break
    else if tag == 'S'.toNat.toUInt8 then
      let n ← str
      statsRef.modify fun s => { s with scenario := n }
      if (← IO.getEnv "LMAP_PROGRESS").isSome then IO.eprintln s!"{← IO.monoMsNow} scenario {n}"
    else if tag == 'R'.toNat.toUInt8 then rngRecord
    else if tag == 'O'.toNat.toUInt8 then w ← mapOp w (← u8)
    else throw s!"unknown record {tag}"

def main (args : List String) : IO UInt32 := do
  let data ← IO.FS.readBinFile args[0]!
  match ← ((run.run { data }).run) with
  | .error e => IO.eprintln s!"PARSE/REPLAY ERROR: {e}"; return 2
  | .ok _ =>
    let s ← statsRef.get
    IO.println s!"TOTAL checks {s.checks} mismatches {s.mismatches} ops {s.ops} faults {s.faults} rng {s.rng}"
    return if s.mismatches == 0 then 0 else 1
