import Lean.Data.Json
import VoidOverflow

/-! Replays the vanilla 1.4.5.8 GrabItems / PickupItem steps in `fixture/steps.json` (exported from
`../native/work/case_*.json`) through the draft and compares carried slots, Void Vault, the world
item's stack and, when it was pulled, its velocity bits and `beingGrabbed`. -/

open Lean Lean4Terria.VoidOverflowDraft

def getNat (j : Json) (k : String) : Nat := ((j.getObjValD k).getNat?).toOption.getD 0
def getBool (j : Json) (k : String) : Bool := ((j.getObjValD k).getBool?).toOption.getD false
def arr (j : Json) : Array Json := (j.getArr?).toOption.getD #[]
def nat (j : Json) : Nat := (j.getNat?).toOption.getD 0
def bits (j : Json) : Float32 := Float32.ofBits (nat j).toUInt32

def slotsOf (j : Json) (n : Nat) : Slots := Id.run do
  let mut s : Slots := Array.replicate n none
  for e in arr j do
    let a := arr e
    s := s.set! (nat a[0]!) (some { item := (nat a[1]!).toUInt16, count := nat a[2]!, prefixId := (nat a[3]!).toUInt8,
                                    favorite := ((a[4]!).getBool?).toOption.getD false })
  return s

/-- maxStack / hasUseStyle / onlyNeedOne come from the fixture (in the repo: OriginalItemStats);
ammo, quest, pickup and ammo-slot facts come from the generated `Tables` through `Traits.vanilla`. -/
def traitsOf (j : Json) : Traits :=
  let get (t : UInt16) : Json := j.getObjValD (toString t.toNat)
  Traits.vanilla (fun t => getNat (get t) "maxStack") (fun t => getBool (get t) "hasUseStyle")
    (fun t => getBool (get t) "onlyNeedOne")

def dropOf (j : Json) : Option Drop :=
  if j.isNull then none else
  let p := arr (j.getObjValD "pos"); let v := arr (j.getObjValD "vel")
  some { stack := { item := (getNat j "type").toUInt16, count := getNat j "stack", prefixId := (getNat j "prefix").toUInt8,
                    favorite := getBool j "favorited" }
         position := ⟨bits p[0]!, bits p[1]!⟩, velocity := ⟨bits v[0]!, bits v[1]!⟩
         width := getNat j "width", height := getNat j "height", beingGrabbed := getBool j "beingGrabbed" }

def showSlots (s : Slots) : String :=
  toString <| (s.toList.zipIdx.filterMap fun (x, i) => x.map fun st => (i, st.item, st.count))

def main (args : List String) : IO UInt32 := do
  let path := args.headD "fixture/steps.json"
  let j ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  let t := traitsOf (j.getObjValD "traits")
  let mut ok := 0
  let mut bad := 0
  let mut perCase : Std.HashMap String (Nat × Nat) := {}
  for st in arr (j.getObjValD "steps") do
    let name := ((st.getObjValD "case").getStr?).toOption.getD "?"
    let b := st.getObjValD "body"
    let bp := arr (b.getObjValD "pos"); let bv := arr (b.getObjValD "vel")
    let body : Body := { position := ⟨bits bp[0]!, bits bp[1]!⟩, velocity := ⟨bits bv[0]!, bits bv[1]!⟩,
                         width := getNat b "width", height := getNat b "height" }
    let latch := getBool st "latch"
    let carried := slotsOf (st.getObjValD "carried") 58
    let vault := slotsOf (st.getObjValD "vault") 40
    let drops := (arr (st.getObjValD "drops")).map dropOf
    if drops.all Option.isNone then continue
    let kind := ((st.getObjValD "kind").getStr?).toOption.getD "tick"
    -- fixture-only per-instance flag (no 1.4.5.8 item type sets uniqueStack)
    let t := match drops.findSome? id with
      | some d => if getBool ((arr (st.getObjValD "drops"))[0]!) "uniqueStack" then { t with uniqueStack := (· == d.stack.item) } else t
      | none => t
    let r : Pickup :=
      if kind == "direct" then
        let d := (drops[0]!).get!
        let got := getItem t carried vault latch d.stack
        ⟨got.carried, got.vault, #[got.rest.map fun s => { d with stack := s }]⟩
      else grab t body false latch carried vault drops
    let e := st.getObjValD "expect"
    let ec := slotsOf (e.getObjValD "carried") 58
    let ev := slotsOf (e.getObjValD "vault") 40
    let eds := (arr (e.getObjValD "drops")).map dropOf
    let sameCarried := (r.carried.map (·.map fun s => (s.item, s.count, s.prefixId))) == (ec.map (·.map fun s => (s.item, s.count, s.prefixId)))
    let sameVault := (r.vault.map (·.map fun s => (s.item, s.count, s.prefixId, s.favorite))) == (ev.map (·.map fun s => (s.item, s.count, s.prefixId, s.favorite)))
    let oneDrop (rd ed : Option Drop) : Bool := match rd, ed with
      | none, none => true
      | some x, some y => x.stack.item == y.stack.item && x.stack.count == y.stack.count &&
          (!y.beingGrabbed || (x.beingGrabbed && x.velocity.x.toBits == y.velocity.x.toBits && x.velocity.y.toBits == y.velocity.y.toBits)) &&
          (y.beingGrabbed || !x.beingGrabbed || kind == "direct")
      | _, _ => false
    let sameDrop := r.items.size == eds.size && (r.items.zip eds).all fun (a, b) => oneDrop a b
    let showDrops (ds : Array (Option Drop)) := repr (ds.map (·.map fun x => (x.stack.count, x.beingGrabbed, x.velocity.x.toBits, x.velocity.y.toBits)))
    let (o, n) := perCase.getD name (0, 0)
    if sameCarried && sameVault && sameDrop then
      ok := ok + 1; perCase := perCase.insert name (o + 1, n + 1)
    else
      bad := bad + 1; perCase := perCase.insert name (o, n + 1)
      IO.println s!"MISMATCH {name} t{getNat st "t"} {kind}: carried {sameCarried} vault {sameVault} drop {sameDrop}"
      IO.println s!"  lean   carried {showSlots r.carried}\n         vault {showSlots r.vault} drops {showDrops r.items}"
      IO.println s!"  native carried {showSlots ec}\n         vault {showSlots ev} drops {showDrops eds}"
  for (name, (o, n)) in perCase.toList.mergeSort (fun a b => a.1 ≤ b.1) do
    IO.println s!"{if o == n then "ok  " else "FAIL"} {name}: {o}/{n}"
  IO.println s!"total {ok}/{ok + bad} steps match"
  return if bad == 0 then 0 else 1
