/-!
# Void Bag pickup overflow — hand port draft (Terraria 1.4.5.8 Classic, single player)

Hand translation of the vanilla methods disassembled in `../native/il/`:

* `Player.GrabItems`            (`P.GrabItems.il`)      contact → `PickupItem`, grab box → `ItemSpace` → pull
* `Player.PickupItem`           (`P.PickupItem.il`)     ordinary items → `GetItem(item, PickupItemFromWorld)`
* `Player.GetItem`              (`P.GetItem.il`)        ammo → occupied → hotbar → empty → Void Vault
* `Player.GetItem_VoidVault` and the two `_VoidBag` fill helpers
* `Player.ItemSpace`, `ItemSpaceForCofveve`, `CanItemSlotAcceptPickup`, `CanGoIntoAmmoOnPickup`
* `Player.FillAmmo`, `Player.DoCoins`, `Player.CanVoidVaultAccept`
* `Player.PullItem_Pickup` (`PullItem_ToVoidVault` = `PullItem_Pickup(12, 5)`) and `PullItem_Common(0.75)`

The vault gate is the per-frame latch `IsVoidVaultEnabled` (`voidVaultInfo` bit 0), which
`Player.Update` sets from `HasItem(4131)` at IL_055e, before `GrabItems` at IL_6b2e. It is *not*
`useVoidBag()` (a live scan of slots 0–57 used by crafting, quick-stack, potions and similar).

The types mirror `Lean4Terria.OriginalItems.Stack` field for field so the adapter in
`INTEGRATION.md` is a rename. Per-type facts come in through `Traits`, so this file compiles on its
own; inside the repo they are filled from `OriginalItemStats`.

Out of scope here (not exercised by the native cases): the `Sets.IsAPickup` heart / star / nebula
effects, magnets (`goldRing`, `manaMagnet`, `lifeMagnet`, `treasureMagnet` grab range), creative
pickup speed, shimmer, `preventAllItemPickups`, multiplayer reservation, achievements, popup text and sounds.
-/

namespace Lean4Terria.VoidOverflowDraft

structure Stack where
  item : UInt16
  count : Nat := 1
  prefixId : UInt8 := 0
  favorite : Bool := false
  deriving BEq, Repr, Inhabited

abbrev Slots := Array (Option Stack)

/-- Per-type item defaults (1.4.5.8). `ammoPickup` is `ammo > 0 && !notAmmo`;
`isPickup` is `ItemID.Sets.IsAPickup`; `uniqueStack` is false for every 1.4.5.8 item. -/
structure Traits where
  maxStack : UInt16 → Nat
  hasUseStyle : UInt16 → Bool
  fitsAmmoSlot : UInt16 → Bool
  canFillEmptyAmmoSlot : UInt16 → Bool
  ammoPickup : UInt16 → Bool
  questItem : UInt16 → Bool
  onlyNeedOne : UInt16 → Bool
  isPickup : UInt16 → Bool := fun _ => false
  uniqueStack : UInt16 → Bool := fun _ => false

def isCoin (item : UInt16) : Bool := 71 ≤ item && item ≤ 74

/-- Carried layout used by `Player.inventory`: 0–49 main, 50–53 coins, 54–57 ammo. -/
def carriedSize : Nat := 58
def vaultSize : Nat := 40

def Stack.canStack (a b : Stack) : Bool := a.item == b.item && a.prefixId == b.prefixId

/-- `Player.CanItemSlotAcceptPickup(slot, item)`. An empty slot always accepts. -/
def acceptsPickup (t : Traits) (slot : Option Stack) (item : Stack) : Bool :=
  match slot with
  | none => true
  | some s => !(s.favorite && t.onlyNeedOne s.item) && s.count < t.maxStack s.item && item.canStack s

/-- `Player.CanVoidVaultAccept`: quest items and item 3822 never enter the vault. -/
def canVoidVaultAccept (t : Traits) (item : Stack) : Bool :=
  !t.questItem item.item && item.item != 3822

/-- `Player.HasItem(type)` over slots 0–57 (the mouse copy in slot 58 is not scanned). -/
def hasItem (carried : Slots) (item : UInt16) : Bool :=
  (carried.extract 0 carriedSize).any (·.any fun s => s.item == item && s.count > 0)

/-- `useVoidBag()`: live scan for an open Void Bag. Pickup does not use it. -/
def useVoidBag (carried : Slots) : Bool := hasItem carried 4131

/-- The value `Player.Update` latches into `IsVoidVaultEnabled` before `GrabItems`. -/
def latchVoidVault (carried : Slots) : Bool := hasItem carried 4131

structure SpaceStatus where
  canTake : Bool
  toVoidVault : Bool
  deriving BEq, Repr

/-- `Player.ItemSpace(Item)` followed by `ItemSpaceForCofveve`. -/
def itemSpace (t : Traits) (carried vault : Slots) (vaultEnabled : Bool) (item : Stack) : SpaceStatus := Id.run do
  if t.isPickup item.item then return ⟨true, false⟩
  if t.uniqueStack item.item && hasItem carried item.item then return ⟨false, false⟩
  let n := if isCoin item.item then 54 else 50
  for i in [:n] do
    if acceptsPickup t (carried[i]?.join) item then return ⟨true, false⟩
  if t.ammoPickup item.item then
    for i in [54:58] do
      let slot := carried[i]?.join
      -- CanGoIntoAmmoOnPickup
      if !(!t.canFillEmptyAmmoSlot item.item && slot.isNone) && acceptsPickup t slot item then
        return ⟨true, false⟩
  for i in [54:58] do
    if let some s := carried[i]?.join then
      if s.count < t.maxStack s.item && item.canStack s then return ⟨true, false⟩
  if vaultEnabled && canVoidVaultAccept t item && vault.any (acceptsPickup t · item) then
    return ⟨true, true⟩
  return ⟨false, false⟩

/-- `Player.DoCoins(i)` on the carried slots. A stack of exactly 100 copper, silver or gold
becomes one coin of the next tier, which is then merged into the first lower-index-agnostic
matching stack among slots 0–53 (the loop keeps scanning with the now-empty slot `i`). -/
partial def doCoins (t : Traits) (carried : Slots) (i : Nat) : Slots := Id.run do
  let some s := carried[i]?.join | return carried
  if !(s.count == 100 && (s.item == 71 || s.item == 72 || s.item == 73)) then return carried
  let mut carried := carried.set! i (some { item := s.item + 1, count := 1 })
  for j in [:54] do
    let some cur := carried[i]?.join | continue   -- inventory[i] became air: nothing matches any more
    let some other := carried[j]?.join | continue
    if other.item == cur.item && j != i && other.count < t.maxStack other.item then
      carried := carried.set! j (some { other with count := other.count + 1 })
      carried := carried.set! i none
      carried := doCoins t carried j
  return carried

/-- Result of one fill helper: the slot array, the remaining item and whether it was used up. -/
structure Fill where
  slots : Slots
  item : Stack
  done : Bool

/-- Shared merge arithmetic of `GetItem_FillIntoOccupiedSlot` and its `_VoidBag` twin. -/
private def mergeInto (t : Traits) (slots : Slots) (i : Nat) (s : Stack) (item : Stack) : Fill :=
  let limit := t.maxStack s.item
  if item.count + s.count ≤ limit then
    ⟨slots.set! i (some { s with count := s.count + item.count }), { item with count := 0 }, true⟩
  else
    ⟨slots.set! i (some { s with count := limit }), { item with count := item.count - (limit - s.count) }, false⟩

/-- `GetItem_FillIntoOccupiedSlot(i)`: `CanItemSlotAcceptPickup` (favorite check), then DoCoins(i). -/
def fillOccupied (t : Traits) (carried : Slots) (item : Stack) (i : Nat) : Fill :=
  match carried[i]?.join with
  | some s =>
    if s.count < t.maxStack s.item && acceptsPickup t (some s) item then
      let f := mergeInto t carried i s item
      { f with slots := doCoins t f.slots i }
    else ⟨carried, item, false⟩
  | none => ⟨carried, item, false⟩

/-- `GetItem_FillEmptyInventorySlot(i)`. -/
def fillEmpty (t : Traits) (carried : Slots) (item : Stack) (i : Nat) : Fill :=
  if (carried[i]?.join).isNone then ⟨doCoins t (carried.set! i (some item)) i, { item with count := 0 }, true⟩
  else ⟨carried, item, false⟩

/-- `Player.FillAmmo`: stack into 54–57 (CanStack only), then the first empty ammo slot
when `CanFillEmptyAmmoSlot`. -/
def fillAmmo (t : Traits) (carried : Slots) (item : Stack) : Fill := Id.run do
  let mut carried := carried
  let mut item := item
  for i in [54:58] do
    let some s := carried[i]?.join | continue
    if s.count < t.maxStack s.item && item.canStack s then
      let f := mergeInto t carried i s item
      carried := doCoins t f.slots i
      item := f.item
      if f.done then return ⟨carried, item, true⟩
  if t.canFillEmptyAmmoSlot item.item then
    for i in [54:58] do
      if (carried[i]?.join).isNone then
        return ⟨doCoins t (carried.set! i (some item)) i, { item with count := 0 }, true⟩
  return ⟨carried, item, false⟩

structure Got where
  carried : Slots
  vault : Slots
  /-- What stays on the ground; `none` when `GetItem` returned `new Item()`. -/
  rest : Option Stack
  deriving Repr

/-- `Player.GetItem(item, settings)` with `settings.CanGoIntoVoidVault` (true for
`PickupItemFromWorld`, `LootAllFromChest` and `RefundConsumedItem`). -/
def getItem (t : Traits) (carried vault : Slots) (vaultEnabled : Bool) (item : Stack)
    (canGoIntoVoidVault : Bool := true) : Got := Id.run do
  if t.uniqueStack item.item && hasItem carried item.item then return ⟨carried, vault, some item⟩
  let coin := isCoin item.item
  let n := if coin then 54 else 50
  let mut carried := carried
  let mut item := item
  if t.fitsAmmoSlot item.item then
    let f := fillAmmo t carried item
    carried := f.slots; item := f.item
    if f.done || item.count == 0 then return ⟨carried, vault, none⟩
  -- occupied pass: coins start at -4 (slots 50..53), then 0..49
  for k in [:(if coin then 4 else 0) + 50] do
    let i := if coin then (if k < 4 then 50 + k else k - 4) else k
    let f := fillOccupied t carried item i
    carried := f.slots; item := f.item
    if f.done then return ⟨carried, vault, none⟩
  if !coin && t.hasUseStyle item.item then
    for i in [:10] do
      let f := fillEmpty t carried item i
      if f.done then return ⟨f.slots, vault, none⟩
  let order := if item.favorite then List.range n else (List.range n).reverse
  for i in order do
    let f := fillEmpty t carried item i
    if f.done then return ⟨f.slots, vault, none⟩
  if canGoIntoVoidVault && vaultEnabled && canVoidVaultAccept t item then
    let mut vault := vault
    -- GetItem_FillIntoOccupiedSlot_VoidBag: CanStack only (no favorite check), no DoCoins
    for i in [:vault.size] do
      let some s := vault[i]?.join | continue
      if s.count < t.maxStack s.item && item.canStack s then
        let f := mergeInto t vault i s item
        vault := f.slots; item := f.item
        if f.done then return ⟨carried, vault, none⟩
    -- GetItem_FillEmptyInventorySlot_VoidBag: stores, then DoCoins(i) on the *carried* slot i
    for i in [:vault.size] do
      if (vault[i]?.join).isNone then
        return ⟨doCoins t carried i, vault.set! i (some item), none⟩
    return ⟨carried, vault, some item⟩
  return ⟨carried, vault, some item⟩

/-! ## GrabItems -/

structure Vec where
  x : Float32
  y : Float32
  deriving BEq, Repr, Inhabited

structure Body where
  position : Vec
  velocity : Vec
  width : Nat := 20
  height : Nat := 42
  deriving Repr, Inhabited

structure Drop where
  stack : Stack
  position : Vec
  velocity : Vec
  width : Nat := 16
  height : Nat := 16
  beingGrabbed : Bool := false
  deriving Repr, Inhabited

private def toI (x : Float32) : Int := x.toInt32.toInt

/-- `Rectangle.Intersects` of the player box grown by `range` with the item hitbox. -/
def inReach (body : Body) (drop : Drop) (range : Int) : Bool :=
  let px := toI body.position.x - range
  let py := toI body.position.y - range
  let pw := (body.width : Int) + 2 * range
  let ph := (body.height : Int) + 2 * range
  let dx := toI drop.position.x
  let dy := toI drop.position.y
  dx < px + pw && px < dx + drop.width && dy < py + ph && py < dy + drop.height

/-- `PullItem_Pickup(item, speed, acc)`: steer toward the player centre. -/
def pullPickup (body : Body) (drop : Drop) (speed : Float32) (acc : Nat) : Vec :=
  let cx := drop.position.x + ((drop.width / 2 : Nat).toFloat.toFloat32)
  let cy := drop.position.y + ((drop.height / 2 : Nat).toFloat.toFloat32)
  let dx := body.position.x + ((body.width / 2 : Nat).toFloat.toFloat32) - cx
  let dy := body.position.y + ((body.height / 2 : Nat).toFloat.toFloat32) - cy
  let len := (dx * dx + dy * dy).toFloat.sqrt.toFloat32
  let k := speed / len
  let dx := dx * k
  let dy := dy * k
  let a := acc.toFloat.toFloat32
  let a1 := (acc - 1).toFloat.toFloat32
  ⟨(drop.velocity.x * a1 + dx) / a, (drop.velocity.y * a1 + dy) / a⟩

private def pullAxis (velocity upper lower : Float32) (positive : Bool) : Float32 :=
  if positive then
    let speed := if velocity < upper then velocity + 0.45 else velocity
    if speed < 0 then speed + 0.45 * 0.75 else speed
  else
    let speed := if velocity > lower then velocity - 0.45 else velocity
    if speed > 0 then speed - 0.45 * 0.75 else speed

/-- `PullItem_Common(item, 0.75)` (same arithmetic as `OriginalItems.grab`). -/
def pullCommon (body : Body) (drop : Drop) : Vec :=
  let right := body.position.x.toFloat + body.width.toFloat * 0.5 > drop.position.x.toFloat + drop.width.toFloat * 0.5
  let down := body.position.y.toFloat + body.height.toFloat * 0.5 > drop.position.y.toFloat + drop.height.toFloat * 0.5
  ⟨pullAxis drop.velocity.x (4 + body.velocity.x) (-4 + body.velocity.x) right, pullAxis drop.velocity.y 4 (-4) down⟩

structure Pickup where
  carried : Slots
  vault : Slots
  items : Array (Option Drop)
  deriving Repr

/-- Single-player `GrabItems` for an unbuffed Classic player (default grab range 42), with the
Void Vault overflow. `vaultEnabled` is the latched `IsVoidVaultEnabled` of this frame. -/
def grab (t : Traits) (body : Body) (selectedEmptyDuringUse : Bool) (vaultEnabled : Bool)
    (carried vault : Slots) (items : Array (Option Drop)) : Pickup := Id.run do
  let mut carried := carried
  let mut vault := vault
  let mut items := items
  for index in [:items.size] do
    let some drop := items[index]?.join | continue
    if inReach body drop 0 then
      if selectedEmptyDuringUse then continue
      let got := getItem t carried vault vaultEnabled drop.stack
      carried := got.carried; vault := got.vault
      items := items.set! index (got.rest.map fun stack => { drop with stack })
    else if inReach body drop 42 then
      let space := itemSpace t carried vault vaultEnabled drop.stack
      if !space.canTake then continue
      let velocity := if space.toVoidVault then pullPickup body drop 12 5 else pullCommon body drop
      items := items.set! index (some { drop with velocity, beingGrabbed := true })
  return ⟨carried, vault, items⟩

end Lean4Terria.VoidOverflowDraft
