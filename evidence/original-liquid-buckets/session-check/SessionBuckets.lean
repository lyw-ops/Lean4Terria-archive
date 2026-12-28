import Lean4Terria.OriginalBankMining
import Lean4Terria.OriginalChestMining
import Lean4Terria.OriginalChests
import Lean4Terria.OriginalCrafting
import Lean4Terria.OriginalLiquid
import Lean4Terria.OriginalPlacement
import Lean4Terria.OriginalPlayerMovement
import Lean4Terria.OriginalSpawn
import Lean4Terria.OriginalStorage
import Lean4Terria.OriginalTileRules
import Lean4Terria.OriginalTree
import Lean4Terria.OriginalLiquidBuckets

namespace Lean4Terria.OriginalSession

open OriginalCollision (Grid single tileIndex)
open OriginalBanks (Stores)
open OriginalItemUse (Timing)
open OriginalItems (Inventory Stack WorldItems)
open OriginalMining (Cell CopperPick HitCache)
open OriginalPlayerMovement (Controls)
open OriginalWorld (Chest Terrain)

inductive OpenStorage where
  | chest (index : Nat)
  | bank (furniture : OriginalBanks.Placed)
  deriving BEq, Repr

private def OpenStorage.source : OpenStorage → OriginalCrafting.Source
  | .chest index => .chest index
  | .bank furniture => .bank furniture.kind

structure State where
  terrain : Terrain
  player : OriginalPlayerMovement.State
  itemUse : Timing := {}
  miningHits : HitCache := {}
  swapHits : HitCache := {}
  inventory : Inventory := OriginalItems.starterInventory
  coinAndAmmo : Inventory := Array.replicate 8 none
  chests : Array Chest := #[]
  banks : Stores := {}
  openStorage : Option OpenStorage := none
  mouseItem : Option Stack := none
  inventoryRefreshTicks : Nat := 0
  worldItems : WorldItems := #[]
  itemRandom : UnifiedRandom := UnifiedRandom.seed 0
  liquids : Option OriginalLiquid.Runtime := none
  foregroundEdits : Array (Nat × Nat) := #[]

private def State.applyLiquidChanges (state : State) (runtime : OriginalLiquid.Runtime)
    (changes : Array OriginalLiquid.Change) : State := Id.run do
  let (drops, runtime) := runtime.takeDrops
  let (_, runtime) := runtime.takeSpawns
  let mut worldItems := state.worldItems
  for drop in drops do
    let position := ⟨single (drop.x * 16), single (drop.y * 16)⟩
    let velocity := ⟨single drop.drawX * 0.1, single drop.drawY * 0.1⟩
    worldItems := OriginalItems.spawnStackWithVelocity worldItems position velocity
      (.ofItem drop.item.toUInt16 drop.stack)
  let edits := changes.filterMap fun change =>
    if change.before.id != change.after.id || change.before.frame != change.after.frame ||
        change.before.shape != change.after.shape || change.before.actuated != change.after.actuated then
      some (change.x, change.y)
    else none
  return { state with
    terrain := runtime.terrain
    liquids := some runtime
    worldItems
    foregroundEdits := state.foregroundEdits ++ edits }

private def State.commitLiquids (state : State) (runtime : OriginalLiquid.Runtime) : State :=
  let (changes, runtime) := runtime.takeChanges
  state.applyLiquidChanges runtime changes

private def State.trackTerrain (state : State) : Terrain :=
  if state.liquids.isSome then state.terrain.trackEdits else state.terrain

private def State.adoptTerrain (state : State) (terrain : Terrain) : State := Id.run do
  let (terrain, written) := terrain.finishEdits
  let state := { state with terrain }
  let some runtime := state.liquids | return state
  let cells := written.toList.eraseDups.filter fun (x, y) =>
    terrain.tile? x y != runtime.terrain.tile? x y
  if cells.isEmpty then return state
  let (_, runtime, itemRandom) := runtime.adoptEditWithRandom (fun _ => terrain) cells state.itemRandom
  let state := { state with
    itemRandom
    foregroundEdits := state.foregroundEdits ++ cells.toArray }
  return state.commitLiquids runtime

def State.carriedItems (state : State) : Inventory := state.inventory ++ state.coinAndAmmo

def State.setCarriedItems (state : State) (items : Inventory) : State :=
  { state with inventory := items.extract 0 state.inventory.size
               coinAndAmmo := items.extract state.inventory.size items.size }

def State.chestAt (state : State) (cell : Cell) : Option Nat :=
  OriginalChests.atTarget state.terrain state.chests state.player.body cell

def State.openChest (state : State) : Option Nat :=
  match state.openStorage with
  | some (.chest index) => some index
  | _ => none

def State.storageAt (state : State) (cell : Cell) : Option OpenStorage :=
  (state.chestAt cell).map .chest |>.orElse fun _ =>
    (OriginalBanks.atTarget state.terrain state.player.body cell).map .bank

def State.toggleStorage (state : State) (target : OpenStorage) : State :=
  let opened := state.openStorage.map OpenStorage.source
  { state with openStorage := if opened == some target.source then none else some target }

/-- TileInteractionsUse tests slots 0–58 first, including the cursor,
then the active Void Bag. The Shadow Key is reusable. -/
def State.unlockChest (state : State) (cell : Cell) : Option State := do
  let index ← OriginalChests.atTarget state.terrain state.chests state.player.body cell
    (includeLocked := true)
  let chest ← state.chests[index]?
  let key ← OriginalChests.unlockKey state.terrain chest
  let carried := state.carriedItems
  let isKey (slot : Option Stack) := slot.any (fun stack => stack.item == key && stack.count > 0)
  let consume (slot : Option Stack) := slot.bind fun stack =>
    if stack.count > 1 then some { stack with count := stack.count - 1 } else none
  if let some slot := carried.findIdx? isKey then
    let terrain ← OriginalChests.unlock state.trackTerrain chest
    let state := if key == 329 then state
      else state.setCarriedItems (carried.set! slot (consume carried[slot]!))
    return ({ state with foregroundEdits := #[] } : State).adoptTerrain terrain
  if isKey state.mouseItem then
    let terrain ← OriginalChests.unlock state.trackTerrain chest
    let mouseItem := if key == 329 then state.mouseItem else consume state.mouseItem
    return ({ state with mouseItem, foregroundEdits := #[] } : State).adoptTerrain terrain
  guard (OriginalBanks.hasBag carried OriginalBanks.openVoidBag)
  let vault := state.banks.items .voidVault
  let slot ← vault.findIdx? isKey
  let terrain ← OriginalChests.unlock state.trackTerrain chest
  let banks := if key == 329 then state.banks
    else state.banks.replace .voidVault (vault.set! slot (consume vault[slot]!))
  return ({ state with banks, foregroundEdits := #[] } : State).adoptTerrain terrain

inductive StorageInteraction where
  | toggled
  | unlocked

def State.interactStorage (state : State) (cell : Cell) : Option (State × StorageInteraction) := do
  if let some target := state.storageAt cell then
    return (state.toggleStorage target, .toggled)
  return (← state.unlockChest cell, .unlocked)

def State.openStorageItems (state : State) : Option Inventory := do
  match ← state.openStorage with
  | .bank furniture => return state.banks.items furniture.kind
  | .chest index =>
    let chest ← state.chests[index]?
    guard (chest.items.all (·.all (fun item => (OriginalChests.stack? item).isSome)))
    return chest.items.map (·.bind OriginalChests.stack?)

def State.replaceOpenStorage (state : State) (slots : Inventory) : State := Id.run do
  match state.openStorage with
  | some (.bank furniture) =>
    return { state with banks := state.banks.replace furniture.kind slots }
  | some (.chest index) =>
    let some chest := state.chests[index]? | return state
    let chest := { chest with items := slots.map (·.map OriginalChests.ofStack) }
    return { state with chests := state.chests.set! index chest }
  | none => return state

def State.storageActionWithGlow (state : State) (action : OriginalStorage.Action)
    (multipliers : OriginalItemSorting.DamageMultipliers := {}) : State × Array (Nat × Float32) := Id.run do
  let some slots := state.openStorageItems | return (state, #[])
  if action == .sortItems then
    let sorted := OriginalItemSorting.sortChestWithGlow multipliers slots
    return (state.replaceOpenStorage sorted.slots, sorted.glow)
  let preserveFavorites := match state.openStorage with
    | some (.bank furniture) => furniture.kind.keepsFavorites
    | _ => false
  if action == .lootAll then
    let result := OriginalStorage.lootAll state.carriedItems slots state.banks.voidVault
      (state.openChest.isSome && state.banks.voidVaultEnabled) preserveFavorites
    let state := state.setCarriedItems result.inventory
    let state := { state with banks := state.banks.replace .voidVault result.vault }
    return (state.replaceOpenStorage result.container, #[])
  let (inventory, slots) :=
    OriginalStorage.apply action state.carriedItems slots state.openChest.isNone
  return ((state.setCarriedItems inventory).replaceOpenStorage slots, #[])

def State.storageAction (state : State) (action : OriginalStorage.Action) : State :=
  (state.storageActionWithGlow action).1

def State.shiftStorage (state : State) (slot : Nat) (intoStorage : Bool) : Option State := do
  let slots ← state.openStorageItems
  let carried := state.carriedItems
  let (inventory, updated) := if intoStorage then OriginalStorage.deposit carried slots slot
    else OriginalStorage.loot carried slots slot
  guard (updated != slots || inventory != carried)
  return (state.setCarriedItems inventory).replaceOpenStorage updated

def State.craftingChests (state : State) (nearbyEnabled : Bool) : Array Nat :=
  OriginalChests.craftingSources state.terrain state.player.body.position state.chests
    state.openChest nearbyEnabled

/-- The open container precedes the open Void Bag, nearby personal banks,
and nearby world chests. One personal inventory is counted only once. -/
def State.craftingStorage (state : State) (nearbyEnabled : Bool) : OriginalCrafting.Storage := Id.run do
  let inventory := state.carriedItems
  let opened := state.openStorage.map OpenStorage.source
  let mut order := opened.toArray
  let voidSource := OriginalCrafting.Source.bank .voidVault
  if opened != some voidSource && OriginalBanks.hasBag inventory OriginalBanks.openVoidBag then
    order := order.push voidSource
  if nearbyEnabled then
    for kind in OriginalBanks.nearby state.terrain state.player.body inventory do
      let source := OriginalCrafting.Source.bank kind
      if !order.contains source then order := order.push source
    for index in state.craftingChests true do
      if state.openChest != some index then order := order.push (.chest index)
  return { chests := state.chests, banks := state.banks, order }

def State.copperPick (state : State) : CopperPick :=
  ⟨state.itemUse, state.miningHits⟩

def State.equipped (state : State) (selected : Nat) : Option Stack :=
  state.mouseItem.or (state.inventory[selected]?.join)

private def State.spawnItemAtPlayer (state : State) (stack : Stack) : State :=
  let body := state.player.body
  let position := body.position + ⟨body.width.toUInt64.toFloat32 / 2 - 8, body.height.toUInt64.toFloat32 / 2 - 8⟩
  let (worldItems, itemRandom) := OriginalItems.spawnStackAt state.worldItems position stack state.itemRandom
  { state with worldItems, itemRandom }

/-- Native SortCoins returns leftover coins through GetOrDropItem before SortAmmo. -/
def State.sortCarried (state : State) (multipliers : OriginalItemSorting.DamageMultipliers := {})
    (locked : Bool := false) : State × Array (Nat × Float32) := Id.run do
  if locked then return (state, #[])
  let (inventory, coins) := OriginalItemSorting.prepareInventoryCoins state.carriedItems
  let mut state := state.setCarriedItems inventory
  for stack in coins do
    let received := OriginalItems.receive state.carriedItems state.banks.voidVault
      state.banks.voidVaultEnabled stack
    state := { state.setCarriedItems received.carried with
      banks := state.banks.replace .voidVault received.vault }
    if let some remaining := received.remainder then
      state := state.spawnItemAtPlayer remaining
  let sorted := OriginalItemSorting.sortInventorySlots multipliers state.carriedItems
  return (state.setCarriedItems sorted.slots, sorted.glow)

/-- Closing the inventory returns the mouse item to the player's bag.
If the bag is full Terraria drops the remainder at the player. -/
def State.returnMouseItem (state : State) : State := Id.run do
  let some stack := state.mouseItem | return state
  let (inventory, remainder) := OriginalItems.store state.carriedItems stack
  let state := { state.setCarriedItems inventory with mouseItem := none }
  let some remaining := remainder | return state
  return state.spawnItemAtPlayer remaining

/-- Start a regular-world character at the world's shared spawn. The caller
can apply spawn clearance before retrying when the spawn is blocked. -/
def start (terrain : Terrain) : Except String State := do
  let header := terrain.header
  let grid := Grid.ofTerrain terrain OriginalTileRules.collision
  let spawn := OriginalSpawn.worldSpawn grid (fun id => OriginalTileRules.canHurtAtSpawn id)
    header.spawnX header.spawnY
  if spawn.requiresClearance then throw "World spawn requires clearance."
  let position := spawn.position 20 42
  let player : OriginalPlayerMovement.State :=
    { body := { position, velocity := ⟨0, 0⟩, fallStart := tileIndex position.y } }
  let itemRandom := UnifiedRandom.seed (OriginalWorld.numericSeed header.seed)
  return { terrain, itemRandom, player }

/-- The desktop world entry settles liquids before finding the spawn and
starts the per-world `UpdateLiquid` stream. -/
def startWithLiquids (terrain : Terrain) (loaderRng : UnifiedRandom) : Except String State := do
  let seed := OriginalWorld.numericSeed terrain.header.seed
  let (runtime, _) := OriginalLiquid.Runtime.load terrain seed loaderRng
    (hooks := OriginalLiquid.objectHooks)
  let (changes, runtime) := runtime.takeChanges
  let state ← start runtime.terrain
  return state.applyLiquidChanges runtime changes

private def State.beginMove (state : State) (input : Controls) : State :=
  let header := state.terrain.header
  { state with player := (state.player.prepareDryTick header.width header.surface).beginOnFoot input }

private def State.finishMove (state : State) : State :=
  let grid := Grid.ofTerrain state.terrain OriginalTileRules.collision
  { state with player := state.player.finishOnFoot grid }

def State.move (state : State) (input : Controls) : State :=
  (state.beginMove input).finishMove

private def State.spawnGroundDrop (state : State) (cell : Cell) (item : UInt16) : State :=
  let (worldItems, itemRandom) := OriginalItems.spawnBlock state.worldItems cell item state.itemRandom
  { state with worldItems, itemRandom }

/-- Use the selected Copper Pickaxe on the current terrain. The item result
describes the direct break. Further objects may drop when they lose support. -/
def State.useCopperPick (state : State) (held : Bool) (target : Option Cell) :
    State × Option UInt16 := Id.run do
  let world : OriginalChestMining.World := {
    terrain := state.trackTerrain, items := state.worldItems, random := state.itemRandom, chests := state.chests }
  let (copperPick, mined) :=
    OriginalChestMining.advance state.copperPick state.player.body
      { surface := state.terrain.header.surface } world held target
  let updated := { state with
    itemUse := copperPick.toTiming
    miningHits := copperPick.hits
    worldItems := mined.items
    itemRandom := mined.random
    chests := mined.chests
    openStorage := state.openStorage.filter fun storage =>
      match storage with
      | .chest index => !mined.freed.contains index
      | .bank _ => true }
  let some cell := target | return (updated.adoptTerrain mined.terrain, none)
  let some id := (state.terrain.tile? cell.x cell.y).bind (·.id)
    | return (updated.adoptTerrain mined.terrain, none)
  if (mined.terrain.tile? cell.x cell.y).any (·.id.isSome) then
    return (updated.adoptTerrain mined.terrain, none)
  let terrain := OriginalPlacement.reframeAfterRemoval mined.terrain cell
  let drop := if OriginalChestMining.isContainerTile id then mined.drops[0]?.map (·.1)
    else if OriginalBankMining.owns id then
      (OriginalBankMining.dropFor id 0).filter fun item => mined.drops.any (·.1 == item)
    else OriginalMining.itemForGround id
  return (updated.adoptTerrain terrain, drop)

private def State.grabItems (state : State) (selected : Nat) : State :=
  let slotEmpty := (state.equipped selected).isNone
  let result := OriginalItems.grabInto state.player.body
    (slotEmpty && state.itemUse.itemAnimation > 0) state.banks.voidVaultEnabled
    state.carriedItems state.banks.voidVault state.worldItems
  { state.setCarriedItems result.carried with
    banks := state.banks.replace .voidVault result.vault
    worldItems := result.items }

private def State.refreshInventory (state : State) : State :=
  let ticks := (state.inventoryRefreshTicks + 1) % 10
  let inventory := if ticks == 0 then
      state.inventory.map (fun slot => slot.filter (·.count > 0))
    else state.inventory
  { state with inventory, inventoryRefreshTicks := ticks }

private def State.replaceUsedStack (state : State) (selected : Nat) (stack : Option Stack) : State :=
  if state.mouseItem.isSome then { state with mouseItem := stack.filter (·.count > 0) }
  else { state with inventory := state.inventory.set! selected stack }

/-- `Player.ItemCheck_UseBuckets` for a held bucket or sponge (`OriginalLiquidBuckets.advance`). The
liquid edit runs during the player update on `itemRandom` (vanilla `SwapRandom("UpdatePlayers")`), then
`commitLiquids` writes it back; `step` still runs `tickFrame` afterwards on the liquid stream. -/
private def State.useBucket (state : State) (selected : Nat) (held : Bool) (target : Option Cell) : State :=
  match state.liquids with
  | none => { state with itemUse := state.itemUse.advance false 0 false }
  | some runtime =>
    let carry : OriginalLiquidBuckets.Carry :=
      { inventory := state.carriedItems, mouse := state.mouseItem
        selected := if state.mouseItem.isSome then 58 else selected }
    let r := OriginalLiquidBuckets.advance runtime state.itemRandom state.itemUse carry
      { held, target, body := state.player.body }
    let state := { state.setCarriedItems (r.carry.inventory.map (·.filter (·.count > 0))) with
      mouseItem := r.carry.mouse.filter (·.count > 0)
      itemUse := r.timing
      itemRandom := r.playerRandom }
    -- GetOrDropItem: Item.RequestNewItem at the player's Center (item box centred there; drops here are 16 x 16)
    let state := match r.overflow with
      | some o =>
        let body := state.player.body
        let position : OriginalCollision.Vector :=
          ⟨body.position.x + single (((body.width / 2 : Nat) : Int) - 8),
           body.position.y + single (((body.height / 2 : Nat) : Int) - 8)⟩
        let velocity : OriginalCollision.Vector := ⟨single o.drawX * 0.1, single o.drawY * 0.1⟩
        { state with worldItems := OriginalItems.spawnStackWithVelocity state.worldItems position velocity o.stack }
      | none => state
    if r.used then state.commitLiquids r.liquids else { state with liquids := some r.liquids }

private def State.useSelected (state : State) (selected : Nat)
    (held : Bool) (target : Option Cell) : State := Id.run do
  let some stack := state.equipped selected
    | return { state with itemUse := state.itemUse.advance false 0 false }
  if OriginalLiquidBuckets.isBucket stack.item then
    return state.useBucket selected held target
  if stack.item == OriginalItems.copperPickaxe then
    return (state.useCopperPick held target).1
  if stack.item == OriginalItems.copperAxe then
    let strike := OriginalTree.advance state.trackTerrain state.player.body state.itemUse
      state.miningHits state.worldItems state.itemRandom held target
    let state := { state with
      worldItems := strike.felled.items
      itemRandom := strike.felled.random
      itemUse := strike.timing
      miningHits := strike.hits }
    return state.adoptTerrain strike.felled.terrain
  if (OriginalChestMining.placeFor stack.item).isSome then
    let placed := OriginalChestMining.place state.trackTerrain state.chests state.player.body
      state.itemUse stack held target
    let state := { state with chests := placed.chests, itemUse := placed.timing }
    return (state.replaceUsedStack selected placed.stack).adoptTerrain placed.terrain
  let placementTile := match stack.item with
    | 36 => some 18
    | 94 => some 19
    | item => (OriginalBanks.tileForItem item).orElse fun _ => OriginalMining.stableTileForItem item
  let some tile := placementTile
    | return { state with itemUse := state.itemUse.advance false 0 false }
  let hasCopperPick := state.inventory.any fun slot =>
    slot.any (fun stack => stack.item == OriginalItems.copperPickaxe && stack.count > 0)
  let result := OriginalPlacement.advance state.trackTerrain state.player.body state.itemUse stack tile
    held target hasCopperPick state.swapHits
  let state := { state with
    itemUse := result.timing
    swapHits := result.swapHits }
  let state := state.replaceUsedStack selected result.stack
  let state := if let (some cell, some drop) := (target, result.drop) then
      { state.spawnGroundDrop cell drop with miningHits := state.miningHits.forget cell }
    else state
  return state.adoptTerrain result.terrain

/-- One Classic preview tick, from player input through world item motion. -/
def State.step (state : State) (input : Controls) (selected : Nat)
    (held : Bool) (target : Option Cell) : State :=
  let openStorage := state.openStorage.filter fun storage => match storage with
    | .chest index => state.chests[index]?.any (OriginalChests.inOpenRange state.terrain state.player.body)
    | .bank furniture => OriginalBanks.inOpenRange state.terrain state.player.body furniture
  let banks := state.banks.updateVoidVaultInfo state.carriedItems
  let state := { state with openStorage, banks, foregroundEdits := #[] }
  let state := ((state.refreshInventory.beginMove input).grabItems selected).finishMove
  let state := state.useSelected selected (held && target.isSome) target
  let grid := Grid.ofTerrain state.terrain OriginalTileRules.collision
  let state := { state with worldItems := OriginalItems.updateDry grid state.worldItems }
  match state.liquids with
  | none => state
  | some runtime => state.commitLiquids runtime.tickFrame

end Lean4Terria.OriginalSession
