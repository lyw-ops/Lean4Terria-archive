import Lean4Terria.Desktop
import Lean4Terria.OriginalCrafting
import Lean4Terria.OriginalDesktopDialogue
import Lean4Terria.OriginalDesktopLiquid
import Lean4Terria.OriginalDesktopRename
import Lean4Terria.OriginalDesktopSign
import Lean4Terria.OriginalDesktopWaterfall
import Lean4Terria.OriginalForestGuideCrafting
import Lean4Terria.OriginalForestNightSky
import Lean4Terria.OriginalForestSky
import Lean4Terria.OriginalForestSkyLighting
import Lean4Terria.OriginalFraming
import Lean4Terria.OriginalPlayerFile
import Lean4Terria.OriginalResidentText
import Lean4Terria.OriginalSession
import Lean4Terria.OriginalWorldExport
import Lean.Data.Json
import Std.Time.Zoned

namespace Lean4Terria.SkeletronVictoryProbe

open Desktop
open OriginalFraming (FramePatch terrainFrame)
open OriginalItems (copperAxe copperPickaxe)
open OriginalMining (Cell stableTileForItem)
open OriginalPlayerFile (Appearance)
open OriginalRecipeCatalog (catalog)
open OriginalWorld (Archive Chest Terrain)

@[extern "terria_original_input"] private opaque originalInput : IO UInt64
@[extern "terria_bucket_splash_ready"] private opaque bucketSplashReady : IO Bool
@[extern "terria_bucket_splash"] private opaque playBucketSplash (pitch volume pan : Float) : IO Unit
@[extern "terria_death_text"] private opaque deathText (label : @& String) (center y : UInt32)
    (scale : Float) (color : UInt32) : IO Unit
@[extern "terria_original_posed_sprite"] private opaque posedSprite (asset : @& String)
    (sourceY width height color : UInt32) (x y pivotX pivotY scale rotation : Float) (mirror : Bool) : IO Unit
@[extern "terria_original_posed_sprite_region"] private opaque posedSpriteRegion (asset : @& String)
    (sourceX sourceY width height color : UInt32)
    (x y pivotX pivotY scale rotation : Float) (mirror : Bool) : IO Unit
@[extern "terria_original_death_templates"] private opaque originalDeathTemplates : IO String
@[extern "terria_original_local_death_date"] private opaque localDeathDate : IO String
@[extern "terria_original_assembly_path"] private opaque originalAssemblyPath : IO String

private def parseDeathTemplates (rows : String) : Except String (Array String) := do
  let mut templates := #[]
  for row in rows.splitOn "\n" do
    let row := row.trimAscii.toString
    if row.isEmpty then continue
    let row := if row.endsWith "," then (row.dropEnd 1).toString else row
    let entry ← (← Lean.Json.parse ("{" ++ row ++ "}")).getObj?
    let [(_, value)] := entry.toList | throw "Invalid original death-text row"
    templates := templates.push (← value.getStr?)
  return templates

private def screenWidth : Nat := 1120
private def screenHeight : Nat := 704
private def tickSeconds : Float := 1 / 60
private def hotbarSize : Nat := 10
private def slotSize : Nat := 52
private def slotStride : Nat := 56
private def inventoryInset : Nat := 20
private def craftTop : Nat := inventoryInset + 5 * slotStride + 32
private def craftSlots : Nat := (screenHeight - craftTop) / slotStride
private def guideSlotLeft : Nat := 73
private def guideSlotTop : Nat := 331 + (screenHeight - 600) / 2
private def guideSlotSize : Nat := 39
private def chestLeft : Nat := 73
private def chestRows : Nat := 4
private def chestSlotSize : Nat := 39
private def chestStep (index : Nat) : Nat := index * 56 * 755 / 1000
private def sideSlotSize : Nat := 39
private def sideSlotStep : Nat := 43
private def coinLeft : Nat := inventoryInset + hotbarSize * slotStride + 7
private def coinTop : Nat := inventoryInset + 35
private def nearbyToggleLeft : Nat := coinLeft
private def nearbyToggleTop : Nat := craftTop - 29
private def nearbyToggleSize : Nat := 26
private def inventorySortLeft : Nat := coinLeft + sideSlotStep
private def inventorySortTop : Nat := inventoryInset + 4 * slotStride
private def inventorySortSize : Nat := 30
private def storageActions : Array OriginalStorage.Action :=
  #[.lootAll, .depositAll, .quickStack, .restock, .sortItems]
private def storageActionLeft : Nat := 506
private def storageActionWidth : Nat := 106
private def storageActionHeight : Nat := 26
private def rightMouseHeld : UInt64 := 56
private def pickupSound : UInt32 := 39
private def unlockSound : UInt32 := 52
private def chestOpenSound : UInt32 := 59
private def chestCloseSound : UInt32 := 60
private def menuTickSound : UInt32 := 61
private def playerHitSound : UInt32 := 63
private def playerDeathSound : UInt32 := 64
private def chatOpenSound : UInt32 := 65
private def skeletronRoarSound : UInt32 := 28

private structure Camera where
  x : Int
  y : Int

private def cameraFor (state : OriginalSession.State) : Camera :=
  let body := state.player.body
  let header := state.terrain.header
  { x := min (header.width * 16 - screenWidth : Nat) <|
      max 0 (body.position.x.toInt32.toInt + (body.width / 2 : Nat) - (screenWidth / 2 : Nat))
    y := min (header.height * 16 - screenHeight : Nat) <|
      max 0 (body.position.y.toInt32.toInt + (body.height / 2 : Nat) - (screenHeight / 2 : Nat)) }

private def Camera.tile (camera : Camera) (x y : Nat) : Int × Int :=
  ((x : Int) * 16 - camera.x, (y : Int) * 16 - camera.y)

private def Camera.viewport (camera : Camera) : OriginalDesktopLiquid.Viewport :=
  ⟨camera.x, camera.y, screenWidth, screenHeight⟩

private def Camera.skyView (camera : Camera) : OriginalForestSky.Camera :=
  ⟨⟨OriginalCollision.single camera.x, OriginalCollision.single camera.y⟩,
    ⟨screenWidth.toFloat32, screenHeight.toFloat32⟩⟩

private def Camera.target (camera : Camera) (x y : Nat) : Option Cell :=
  if x < screenWidth && y < screenHeight then
    some ⟨(camera.x + (x : Int)).toNat / 16, (camera.y + (y : Int)).toNat / 16⟩
  else none

private structure Scene where
  state : OriginalSession.State
  liquidRenderer : OriginalDesktopLiquid.Renderer := {}
  waterfallRenderer : OriginalDesktopWaterfall.Renderer := {}
  sky : OriginalForestSky.Sky := {}
  skyAtmosphere : Float32 := 1
  waterScene : OriginalSceneWaterStyle.State := OriginalSceneWaterStyle.State.teleported
  appearance : Appearance := default
  dirtyFrames : Std.HashSet (Nat × Nat) := {}
  selected : Nat := 1
  bufferedSelection : Option Nat := none
  inventoryOpen : Bool := false
  rename : OriginalStorageRename.State := {}
  renamePressed : Option OriginalStorageRename.Keyboard.Part := none
  renameHovered : Option OriginalStorageRename.Keyboard.Part := none
  openSign : Option Cell := none
  signEdit : Option OriginalDesktopSign.Edit := none
  talk : OriginalForestGuideDialogue.State := {}
  talkPortraitFrame : Nat := 0
  talkLeftRelease : Bool := true
  guideCraft : Option OriginalForestGuideCrafting.State := none
  bossNotice : Option (String × Nat) := none
  nearbyCrafting : Bool := true
  chestRow : Nat := 0
  chestLids : Array (Nat × Nat) := #[]
  splitClock : OriginalStorage.SplitClock := {}
  recipeFocus : Option Nat := none
  recipePosition : Nat := 0
  recipeScroll : Nat := 0
  activeCraft : Option Nat := none
  focusedOnMouseDown : Bool := false
  respawnJumpHeld : Bool := false
  tick : Nat := 0
  inventoryGlow : Array (Nat × Float32 × Nat) := #[]
  storageGlow : Array (Nat × Float32 × Nat) := #[]

private def pressed (keys index : UInt64) : Bool :=
  (keys &&& (1 <<< index)) != 0

private def playDialogueSound (effects : OriginalForestGuideDialogue.Effects) : IO Unit := do
  match effects.sound with
  | some 11 => sound chestCloseSound
  | some 12 => sound menuTickSound
  | some 24 => sound chatOpenSound
  | _ => pure ()

private def markFrameNeighbors (dirty : Std.HashSet (Nat × Nat)) (x y : Nat) :
    Std.HashSet (Nat × Nat) := Id.run do
  let mut dirty := dirty
  for nx in [x - 1:x + 2] do
    for ny in [y - 1:y + 2] do
      dirty := dirty.insert (nx, ny)
  return dirty

private def Scene.updateTerrain (scene : Scene) (state : OriginalSession.State) : Scene :=
  let dirtyFrames := state.foregroundEdits.foldl
    (fun dirty (x, y) => markFrameNeighbors dirty x y) scene.dirtyFrames
  { scene with state, dirtyFrames }

private def Scene.currentChest (scene : Scene) : Option Chest :=
  scene.state.openChest.bind fun index => scene.state.chests[index]?

private def chestRenameTile (terrain : Terrain) (chest : Chest) : Option OriginalStorageRename.ContainerTile := do
  let tile ← terrain.tile? chest.x.toNat chest.y.toNat
  let id ← tile.id
  let (frameX, _) ← tile.frame
  OriginalStorageRename.ContainerTile.ofTile id.toNat frameX.toNat

private def Scene.renameIndex (scene : Scene) : Int :=
  (scene.state.openChest.map Int.ofNat).getD (-1)

private def Scene.renameName (scene : Scene) : String :=
  (scene.currentChest.map (·.name)).getD ""

private def Scene.storageSize (scene : Scene) : Nat :=
  match scene.state.openStorage with
  | some (.bank furniture) => (scene.state.banks.items furniture.kind).size
  | _ => (scene.currentChest.map (·.items.size)).getD 0

private def inside (x y left top width height : Nat) : Bool :=
  x ≥ left && x < left + width && y ≥ top && y < top + height

private def nearbyToggleAt (x y : Nat) : Bool :=
  inside x y nearbyToggleLeft nearbyToggleTop nearbyToggleSize nearbyToggleSize

private def Scene.inventorySortAt (scene : Scene) (x y : Nat) : Bool :=
  scene.inventoryOpen && scene.state.openStorage.isNone &&
    inside x y inventorySortLeft inventorySortTop (inventorySortSize + 1) (inventorySortSize + 1)

private def storageActionAt (x y : Nat) : Option OriginalStorage.Action :=
  if inside x y storageActionLeft craftTop storageActionWidth
      (storageActions.size * storageActionHeight) then storageActions[(y - craftTop) / storageActionHeight]?
  else none

private def Scene.renameButtonAt (scene : Scene) (x y : Nat) : Bool :=
  scene.state.openChest.isSome &&
    inside x y storageActionLeft (craftTop + storageActions.size * storageActionHeight)
      storageActionWidth storageActionHeight

private def Scene.renameCancelAt (scene : Scene) (x y : Nat) : Bool :=
  scene.rename.editChest && scene.state.openChest.isSome &&
    inside x y storageActionLeft (craftTop + (storageActions.size + 1) * storageActionHeight)
      storageActionWidth storageActionHeight

private def Scene.storageUnderMouse (scene : Scene) (x y : Nat) : Bool :=
  scene.state.openStorage.isSome && (inside x y chestLeft (craftTop - 22)
    (chestStep hotbarSize) (chestStep chestRows + 22) || (storageActionAt x y).isSome ||
    scene.renameButtonAt x y || scene.renameCancelAt x y)

private def Scene.storageSlotAt (scene : Scene) (x y : Nat) : Option Nat := do
  let column ← (List.range hotbarSize).find? fun column =>
    x ≥ chestLeft + chestStep column && x < chestLeft + chestStep column + chestSlotSize
  let row ← (List.range chestRows).find? fun row =>
    y ≥ craftTop + chestStep row && y < craftTop + chestStep row + chestSlotSize
  let index := (scene.chestRow + row) * hotbarSize + column
  guard (index < scene.storageSize)
  return index

private def sideSlotAt (x y : Nat) : Option Nat := do
  guard (inside x y coinLeft coinTop (2 * sideSlotStep) (4 * sideSlotStep))
  let dx := x - coinLeft
  let dy := y - coinTop
  guard (dx % sideSlotStep < sideSlotSize && dy % sideSlotStep < sideSlotSize)
  return 4 * (dx / sideSlotStep) + dy / sideSlotStep

private def craftingListAt (x y : Nat) : Bool :=
  inside x y inventoryInset craftTop slotStride (craftSlots * slotStride)

private def Scene.craftDetailsLeft (scene : Scene) : Nat :=
  if scene.state.openStorage.isSome then storageActionLeft + storageActionWidth + 12
  else if scene.guideCraft.isSome then guideSlotLeft + 3 * slotStride
  else inventoryInset + slotStride

private def Scene.inventoryUnderMouse (scene : Scene) (x y : Nat) : Bool :=
  let rows := if scene.inventoryOpen then 5 else 1
  (x ≥ inventoryInset && x < inventoryInset + hotbarSize * slotStride &&
    y ≥ inventoryInset && y < inventoryInset + rows * slotStride) ||
  (scene.inventoryOpen && (scene.storageUnderMouse x y || nearbyToggleAt x y || scene.inventorySortAt x y ||
    inside x y coinLeft coinTop (2 * sideSlotStep) (4 * sideSlotStep) ||
    craftingListAt x y || (scene.guideCraft.isSome && inside x y guideSlotLeft guideSlotTop guideSlotSize guideSlotSize) ||
    (scene.recipeFocus.isSome && inside x y scene.craftDetailsLeft craftTop
      (screenWidth - scene.craftDetailsLeft) (screenHeight - craftTop))))

private def Scene.focusRecipe (scene : Scene) (recipes : Array Nat) (position : Nat) : Scene :=
  let position := min position (recipes.size - 1)
  let scroll := min scene.recipeScroll (recipes.size - craftSlots)
  let scroll := min position (max scroll (position + 1 - craftSlots))
  { scene with recipeFocus := recipes[position]?, recipePosition := position, recipeScroll := scroll }

private def Scene.refocusRecipe (scene : Scene) (recipes : Array Nat) : Scene :=
  let position := scene.recipeFocus.bind fun index => recipes.findIdx? (· == index)
  scene.focusRecipe recipes (position.getD scene.recipePosition)

private def Scene.withInventoryResult (scene : Scene) (result : OriginalCrafting.Result) : Scene :=
  { scene with state := { scene.state with inventory := result.inventory, mouseItem := result.mouseItem } }

private def Scene.recipes (scene : Scene) : Array Nat :=
  match scene.guideCraft.bind (·.guideItem) with
  | some material => catalog.guideRecipes material.item.toNat
  | none => scene.state.availableRecipes scene.nearbyCrafting

private def guideMaterialTable : Array Bool := OriginalForestGuideCrafting.materialTable catalog

private def guideMaterial (item : Nat) : Bool := guideMaterialTable[item]?.getD false

private def Scene.withGuideCraft (scene : Scene) (craft : OriginalForestGuideCrafting.State) : Scene :=
  { scene with
    guideCraft := some craft
    state := { scene.state.setCarriedItems craft.inventory with mouseItem := craft.mouseItem } }

private def Scene.guideCraftWithItems (scene : Scene) (craft : OriginalForestGuideCrafting.State) :
    OriginalForestGuideCrafting.State :=
  { craft with inventory := scene.state.carriedItems, mouseItem := scene.state.mouseItem }

private def Scene.controlGuideSlot (scene : Scene) (keys : UInt64) (x y : Nat) : IO Scene := do
  let some craft := scene.guideCraft | return scene
  let craft := OriginalForestGuideCrafting.drawTick craft
  if !inside x y guideSlotLeft guideSlotTop guideSlotSize guideSlotSize then
    return { scene with guideCraft := some craft }
  let (craft, effects) := OriginalForestGuideCrafting.guideSlot guideMaterial
    { left := pressed keys 3, right := pressed keys rightMouseHeld, shift := pressed keys 63 }
    (scene.guideCraftWithItems craft)
  for effect in effects.sounds do
    sound (if effect == 7 then pickupSound else menuTickSound)
  return scene.withGuideCraft craft

private def Scene.controlCrafting (scene : Scene) (keys : UInt64) (x y : Nat) : Scene := Id.run do
  let down := pressed keys 57 || pressed keys rightMouseHeld
  let clicked := pressed keys 3 || pressed keys 4
  let wheelUp := pressed keys 60
  let wheelDown := pressed keys 61
  if !craftingListAt x y || !(down || wheelUp || wheelDown) then return scene
  let recipes := scene.recipes
  let scene := scene.refocusRecipe recipes
  if wheelUp || wheelDown then
    let next := if wheelUp then scene.recipePosition - 1 else scene.recipePosition + 1
    return scene.focusRecipe recipes next
  if x - inventoryInset ≥ slotSize || (y - craftTop) % slotStride ≥ slotSize then return scene
  let row := scene.recipeScroll + (y - craftTop) / slotStride
  let some index := recipes[row]? | return scene
  if scene.recipeFocus != some index then
    return if clicked then
      { scene.focusRecipe recipes row with
        focusedOnMouseDown := true
        splitClock := { scene.splitClock with cooldown := 15 } }
    else scene
  if (scene.guideCraft.bind (·.guideItem)).isSome || scene.focusedOnMouseDown || scene.splitClock.cooldown > 1 ||
      scene.activeCraft.any (· != index) ||
      scene.state.itemUse.itemAnimation != 0 then return scene
  let batch := (scene.splitClock.extra + 1) * (if pressed keys 63 then 10 else 1)
  let some state := scene.state.craftRecipe scene.nearbyCrafting index batch | return scene
  return { scene with state, splitClock := scene.splitClock.refresh, activeCraft := some index }

private def Scene.clickStorageSlot (scene : Scene) (slot : Nat) (shift : Bool) : Scene := Id.run do
  if shift then
    if let some state := scene.state.shiftStorage slot false then return { scene with state }
  let some slots := scene.state.openStorageItems | return scene
  let keepFavorites := match scene.state.openStorage with
    | some (.bank furniture) => furniture.kind.keepsFavorites
    | _ => false
  let result := OriginalCrafting.clickSlot slots scene.state.mouseItem slot keepFavorites
  let state := scene.state.replaceOpenStorage result.inventory
  return { scene with state := { state with mouseItem := result.mouseItem } }

private def toggleBagIn (scene : Scene) (slot : Option OriginalItems.Stack) : Option OriginalItems.Stack := do
  guard (scene.state.itemUse.itemAnimation == 0)
  let stack ← slot
  guard (!scene.state.mouseItem.any (·.canStack stack))
  OriginalBanks.toggleBag stack

private def Scene.rightClickStorage (scene : Scene) (slot : Nat) (pressedNow : Bool) : Scene := Id.run do
  if scene.state.itemUse.itemAnimation > 0 then return scene
  let some slots := scene.state.openStorageItems | return scene
  let item := slots[slot]?.join
  if let some stack := toggleBagIn scene item then
    if !pressedNow then return scene
    return { scene with state := scene.state.replaceOpenStorage (slots.set! slot (some stack)) }
  let some (splitClock, item, mouseItem) := scene.splitClock.take item scene.state.mouseItem | return scene
  let state := scene.state.replaceOpenStorage (slots.set! slot item)
  return { scene with splitClock, state := { state with mouseItem } }

private def updateSortGlow (old : Array (Nat × Float32 × Nat))
    (new : Array (Nat × Float32)) (tick : Nat) : Array (Nat × Float32 × Nat) :=
  old.filter (fun (slot, _, expires) => expires > tick && !new.any (·.1 == slot)) ++
    new.map (fun (slot, hue) => (slot, hue, tick + 301))

private def Scene.controlInventory (scene : Scene) (keys : UInt64) (x y : Nat) : Scene := Id.run do
  let inventoryOpen := if pressed keys 33 then !scene.inventoryOpen else scene.inventoryOpen
  let state := if inventoryOpen then scene.state else { scene.state with openStorage := none }
  let mut selected := scene.bufferedSelection.getD scene.selected
  for index in [:hotbarSize] do
    let key := if index < 8 then index + 8 else index + 50
    if pressed keys key.toUInt64 then selected := index
  if !scene.storageUnderMouse x y && !(inventoryOpen && craftingListAt x y) then
    if pressed keys 60 then selected := (selected + hotbarSize - 1) % hotbarSize
    if pressed keys 61 then selected := (selected + 1) % hotbarSize
  let scene := { scene with
    state
    inventoryOpen
    bufferedSelection := if selected == scene.selected then none else some selected
    storageGlow := if inventoryOpen then scene.storageGlow else #[] }
  if inventoryOpen then
    if scene.inventorySortAt x y then
      if !pressed keys 3 then return scene
      let (state, glow) := state.sortCarried
      return { scene with state, inventoryGlow := updateSortGlow scene.inventoryGlow glow scene.tick }
    if nearbyToggleAt x y && pressed keys 3 then
      return { scene with nearbyCrafting := !scene.nearbyCrafting }
    if scene.storageUnderMouse x y then
      if let some action := storageActionAt x y then
        if !pressed keys 3 then return scene
        let (state, glow) := scene.state.storageActionWithGlow action
        return { scene with state, storageGlow := updateSortGlow scene.storageGlow glow scene.tick }
      let maxRow := (scene.storageSize + hotbarSize - 1) / hotbarSize - chestRows
      let row := if pressed keys 60 then scene.chestRow - 1
        else if pressed keys 61 then min maxRow (scene.chestRow + 1) else scene.chestRow
      let scene := { scene with chestRow := row }
      if let some slot := scene.storageSlotAt x y then
        if pressed keys 3 then return scene.clickStorageSlot slot (pressed keys 63)
        if pressed keys rightMouseHeld then return scene.rightClickStorage slot (pressed keys 4)
      return scene
    if pressed keys 3 then
      if let some slot := sideSlotAt x y then
        if pressed keys 63 then
          if let some state := scene.state.shiftStorage (scene.state.inventory.size + slot) true then
            return { scene with state }
        let cursor := scene.state.mouseItem
        let isCoin (stack : OriginalItems.Stack) := stack.item ≥ 71 && stack.item ≤ 74
        if cursor.all (fun stack => if slot < 4 then isCoin stack else OriginalItemStats.fitsAmmoSlot stack.item) then
          let result := OriginalCrafting.clickSlot scene.state.coinAndAmmo cursor slot
          return { scene with state := { scene.state with
            coinAndAmmo := result.inventory, mouseItem := result.mouseItem } }
        return scene
    if (pressed keys 3 || pressed keys 4) && x ≥ inventoryInset && y ≥ inventoryInset then
      let col := (x - inventoryInset) / slotStride
      let row := (y - inventoryInset) / slotStride
      if col < hotbarSize && row < 5 && (x - inventoryInset) % slotStride < slotSize &&
          (y - inventoryInset) % slotStride < slotSize then
        let slot := row * hotbarSize + col
        if pressed keys 3 then
          if let some craft := scene.guideCraft then
            if pressed keys 63 then
              let (craft, _) := OriginalForestGuideCrafting.inventorySlot guideMaterial slot
                { left := true, shift := true } (scene.guideCraftWithItems craft)
              return scene.withGuideCraft craft
          if pressed keys 63 then
            if let some state := scene.state.shiftStorage slot true then return { scene with state }
          let result := OriginalCrafting.clickSlot scene.state.inventory scene.state.mouseItem slot
          return scene.withInventoryResult result
        if let some stack := toggleBagIn scene scene.state.inventory[slot]?.join then
          let inventory := scene.state.inventory.set! slot (some stack)
          return { scene with state := { scene.state with inventory } }
        return scene
    return scene
  if pressed keys 3 && y ≥ inventoryInset &&
      y < inventoryInset + slotSize && x ≥ inventoryInset &&
      x < inventoryInset + hotbarSize * slotStride && (x - inventoryInset) % slotStride < slotSize then
    selected := (x - inventoryInset) / slotStride
  return { scene with
    bufferedSelection := if selected == scene.selected then none else some selected
    activeCraft := none
    focusedOnMouseDown := false }

private def Scene.interactStorage (scene : Scene) (keys : UInt64) (x y : Nat) : Scene × Bool := Id.run do
  if !pressed keys 4 || scene.inventoryUnderMouse x y || scene.state.mouseItem.isSome then return (scene, false)
  let some tile := (cameraFor scene.state).target x y | return (scene, false)
  match scene.state.interactStorage tile with
  | some (state, .toggled) =>
    return ({ scene with state, inventoryOpen := true, chestRow := 0, storageGlow := #[],
                         openSign := none, signEdit := none }, false)
  | some (state, .unlocked) => return (scene.updateTerrain state, true)
  | none => return (scene, false)

private def Scene.signUnderMouse (scene : Scene) (x y : Nat) : Option Cell := do
  guard (!scene.state.health.dead && !scene.inventoryUnderMouse x y)
  let tile ← (cameraFor scene.state).target x y
  guard (OriginalMining.inToolRange scene.state.player.body tile 5 3 0)
  scene.state.signOrigin tile

private def Scene.signInReach (scene : Scene) (origin : Cell) : Bool :=
  !scene.state.health.dead && scene.state.signOrigin origin == some origin &&
    (scene.state.signAt origin).isSome &&
    [origin, ⟨origin.x + 1, origin.y⟩, ⟨origin.x, origin.y + 1⟩, ⟨origin.x + 1, origin.y + 1⟩].any
      (fun cell => OriginalMining.inToolRange scene.state.player.body cell 5 3 0)

private def Scene.signPanel (scene : Scene) : IO (Option OriginalDesktopSign.Panel) := do
  let some sign := scene.openSign.bind scene.state.signAt | return none
  let text := (scene.signEdit.map (fun edit => OriginalStorageRename.ofUtf16 edit.text)).getD sign.text
  return some (← OriginalDesktopSign.panel screenWidth text scene.signEdit.isSome)

private def Scene.closeSign (scene : Scene) : IO Scene := do
  sound chestCloseSound
  return { scene with openSign := none, signEdit := none }

private def Scene.controlSign (scene : Scene) (panel : Option OriginalDesktopSign.Panel)
    (keys : UInt64) (x y : Nat) : IO (Option Scene) := do
  if let some origin := scene.openSign then
    if pressed keys 33 then
      return some (← if scene.signEdit.isSome then pure { scene with signEdit := none } else scene.closeSign)
    if pressed keys 3 && panel.any (fun view => view.contains x y) then
      match panel.bind (fun view => view.buttonAt x y) with
      | some .close => return some (← scene.closeSign)
      | some .edit =>
        sound menuTickSound
        if let some edit := scene.signEdit then
          let state := scene.state.writeSign origin (OriginalStorageRename.ofUtf16 edit.text)
          return some { scene with state, signEdit := none }
        discard OriginalDesktopRename.readCharacters
        let signEdit := scene.state.signAt origin |>.map (OriginalDesktopSign.Edit.start ∘ OriginalWorld.Sign.text)
        return some { scene with signEdit }
      | none => return some scene
  if !pressed keys 4 || panel.any (fun view => view.contains x y) then return none
  let some origin := scene.signUnderMouse x y | return none
  if scene.openSign == some origin then return some (← scene.closeSign)
  let state := { scene.state with openStorage := none }
  let state := if (state.signAt origin).isSome then state else state.writeSign origin ""
  if (state.signAt origin).isNone then return some scene
  sound chestOpenSound
  return some { scene with state, openSign := some origin, inventoryOpen := false, signEdit := none }

private def Scene.applyRename (scene : Scene)
    (result : OriginalStorageRename.State × Array OriginalStorageRename.Effect) : IO Scene := do
  let (rename, effects) := result
  let mut scene := { scene with rename }
  for effect in effects do
    match effect with
    | .sound 10 => sound chestOpenSound
    | .sound 11 => sound chestCloseSound
    | .sound _ => sound menuTickSound
    | .setName index name => scene := { scene with state := scene.state.renameOpenChest index name }
    | .clipboard text => Desktop.setClipboard text
    | .closeKeyboard =>
      scene := { scene with
        inventoryOpen := !scene.state.health.dead
        renamePressed := none
        renameHovered := none }
  return scene

private def Scene.openRenameAt (scene : Scene) (keys : UInt64) (x y : Nat) : IO Scene := do
  if !scene.inventoryOpen || !pressed keys 3 || !scene.renameButtonAt x y then return scene
  let some chest := scene.currentChest | return scene
  let some tile := chestRenameTile scene.state.terrain chest | return scene
  discard OriginalDesktopRename.readCharacters
  scene.applyRename (OriginalStorageRename.renameButton scene.rename scene.renameIndex chest.name tile)

private def renamePoint (x y : Nat) : Float32 × Float32 :=
  (x.toUInt64.toFloat32, y.toUInt64.toFloat32)

private def Scene.controlRenamePointer (scene : Scene) (keys : UInt64) (x y : Nat) : IO (Scene × Bool) := do
  let some keyboard := scene.rename.keyboard | return (scene, false)
  let pointer := renamePoint x y
  let panel ← OriginalDesktopRename.panel screenWidth screenHeight keyboard pointer
  if panel.hovered.isSome && panel.hovered != scene.renameHovered then sound menuTickSound
  let scene := { scene with renameHovered := panel.hovered }
  if pressed keys 3 && panel.hovered.isNone then
    if scene.renameButtonAt x y then
      return (← scene.applyRename (OriginalStorageRename.submit scene.rename scene.renameIndex scene.renameName), false)
    if scene.renameCancelAt x y then
      return (← scene.applyRename (OriginalStorageRename.cancelButton scene.rename), false)
  if pressed keys 3 then return ({ scene with renamePressed := panel.hovered }, false)
  if !pressed keys 57 then
    if let some part := scene.renamePressed then
      let scene := { scene with renamePressed := none }
      if panel.hovered == some part then
        let result := OriginalStorageRename.Keyboard.click scene.rename keyboard.keyState part
          scene.renameIndex scene.renameName
        return (← scene.applyRename result, false)
      return (scene, false)
  if pressed keys 4 && !panel.blocksWorld pointer then
    let (changed, unlocked) := scene.interactStorage keys x y
    if unlocked || changed.state.openStorage != scene.state.openStorage then
      return (← changed.applyRename (OriginalStorageRename.interactWithContainer scene.rename), unlocked)
  return (scene, false)

private def Scene.advanceRename (scene : Scene) (enter : Bool) (focused : Bool) : IO Scene := do
  if scene.rename.keyboard.isNone then return scene
  let rename := OriginalStorageRename.afterPlayerUpdate scene.rename scene.renameIndex
  let frame ← if focused then OriginalDesktopRename.readFrame rename.input enter else pure {}
  scene.applyRename (OriginalStorageRename.drawFrame rename frame scene.renameIndex scene.renameName)

private abbrev ResidentText := String → Option String

private structure ResidentResources where
  fonts : OriginalDesktopDialogue.Renderer
  dictionary : OriginalResidentText.Dict

private def ResidentResources.load : IO ResidentResources := do
  let fonts ← OriginalDesktopDialogue.Renderer.load
  let path ← originalAssemblyPath
  let bytes ← IO.FS.readBinFile ⟨path⟩
  let dictionary ← IO.ofExcept ((OriginalResidentText.load bytes).mapError fun e => IO.userError (reprStr e))
  return { fonts, dictionary }

private def Scene.localize (scene : Scene) (resources : ResidentResources)
    (playerName : String) : ResidentText :=
  let header := scene.state.terrain.header
  let world : OriginalResidentText.World := {
    playerName, worldName := header.name, dayTime := scene.state.dayTime
    bloodMoon := header.bloodMoon, eclipse := header.eclipse, hardMode := header.hardMode
    raining := header.raining, crimson := header.crimson, downedGolemBoss := header.downedGolem
    npcs := scene.state.combat.residents.filterMap fun n =>
      if !n.active then none
      else some (n.kind.typeId.toNat, if !n.name.isEmpty then n.name
        else if n.kind == .guide then "Guide" else "Old Man")
    homeless := some ((OriginalDesktopDialogue.Talk.resident scene.state scene.talk).any (·.homeless))
    zoneGraveyard := some (((scene.state.forest.map (·.playerFlags)).getD []).lookup "ZoneGraveyard" |>.getD false)
    deathsPVE := some scene.state.health.deathsPVE }
  let env := OriginalResidentText.env resources.dictionary world
  fun key => if key.startsWith "GuideHelpText." then
      (resources.dictionary.textIfConditionsMet env key).toOption.join
    else (resources.dictionary.text env key).toOption

private structure ResidentPanel where
  buttons : Array OriginalForestChatLayout.Button
  layout : OriginalForestChatLayout.Output

private def Scene.residentPanel (scene : Scene) (renderer : OriginalDesktopDialogue.Renderer)
    (localize : ResidentText) (keys : UInt64) (x y : Nat) : Option ResidentPanel := do
  let resident ← OriginalDesktopDialogue.Talk.resident scene.state scene.talk
  let text ← match scene.talk.text with
    | .none => none
    | .key "TownNPCMood_Guide.NoHome" => do
      let first ← localize "TownNPCMood_Guide.NoHome"
      let last ← localize "HousingText.HousingRequirements"
      some (first ++ "\n\n" ++ last)
    | line => localize line.toKey
  let portrait := match resident.kind with
    | .guide => OriginalForestChatLayout.guidePortrait
      (if resident.name.isEmpty then (localize "NPCName.Guide").getD "Guide" else resident.name)
      scene.talkPortraitFrame
    | .oldMan => OriginalForestChatLayout.oldManPortrait scene.talkPortraitFrame
  let buttons := match resident.kind with
    | .guide => OriginalForestChatLayout.guideButtons resident.homeless false
    | .oldMan => OriginalForestChatLayout.oldManButtons (OriginalDesktopDialogue.Talk.time scene.state).isDay
  let layout ← (renderer.layout {
    screenWidth, screenHeight, mouseX := x, mouseY := y, text, buttons, portrait := some portrait
    mouseLeft := pressed keys 57, mouseLeftRelease := scene.talkLeftRelease || !pressed keys 57
    time := ((scene.tick % 216000).toFloat / 60).toFloat32 }).toOption
  return { buttons, layout }

private def Scene.finishGuideCraft (scene : Scene) : Scene :=
  let state := (scene.guideCraft.bind (·.guideItem)).map scene.state.returnInterfaceItem |>.getD scene.state
  { scene with guideCraft := none, state }

private def Scene.closeTalk (scene : Scene) : IO Scene := do
  let (talk, effects) := OriginalForestGuideDialogue.closeButton scene.talk
  playDialogueSound effects
  return { scene.finishGuideCraft with talk }

private def Scene.checkTalkRange (scene : Scene) : IO Scene := do
  if scene.talk.talkNPC < 0 then return scene
  let (talk, effects) := OriginalDesktopDialogue.Talk.closeIfOutOfReach scene.state scene.talk
  playDialogueSound effects
  let scene := if talk.talkNPC < 0 then scene.finishGuideCraft else scene
  return { scene with talk }

private def Scene.clickTalkButton (scene : Scene) (localize : ResidentText)
    (button : OriginalForestChatLayout.Interaction) : IO Scene := do
  match button with
  | .close => scene.closeTalk
  | .help =>
    let .ok (talk, effects) := OriginalDesktopDialogue.Talk.help scene.state (fun key => (localize key).isSome) scene.talk | return scene
    playDialogueSound effects
    return { scene with talk }
  | .housing =>
    sound menuTickSound
    return { scene with talk := { scene.talk with text := .key "TownNPCMood_Guide.NoHome", cornerItem := -1 } }
  | .crafting =>
    let (crafting, _) := OriginalForestGuideCrafting.craftingButton .classic { dialogue := scene.talk }
    sound menuTickSound
    return { scene with
      inventoryOpen := true, guideCraft := some crafting, talk := crafting.dialogue
      recipeFocus := none, recipePosition := 0, recipeScroll := 0 }
  | .curse =>
    let (table, cursor) := scene.state.outerRandom.state
    let (combat, talk, announce) := scene.state.combat.curse (OriginalDesktopDialogue.Talk.time scene.state)
      scene.talk ⟨table, cursor⟩
    let notice := if announce then do
        let name ← localize "NPCName.SkeletronHead"
        let raw ← localize "Announcement.HasAwoken"
        let message ← (OriginalResidentText.appendFormat "Announcement.HasAwoken" raw #[name]).toOption
        some (message, scene.tick + 360)
      else scene.bossNotice
    return { scene with talk, state := { scene.state with combat }, bossNotice := notice }
  | _ => return scene

private def Scene.advanceTalk (scene : Scene) (panel : Option ResidentPanel) (localize : ResidentText)
    (keys : UInt64) (x y : Nat) (mouseInterface tileInteraction : Bool) : IO Scene := do
  let scene := { scene with
    talkLeftRelease := (panel.map (fun p : ResidentPanel => p.layout.mouseLeftRelease)).getD (!pressed keys 57)
    talkPortraitFrame := (panel.bind (·.layout.frameCounter)).getD scene.talkPortraitFrame }
  let clicked := panel.bind fun p => p.layout.clicked.bind (fun index => p.buttons[index]?)
  let scene ← if let some button := clicked then scene.clickTalkButton localize button.kind else pure scene
  let right := pressed keys rightMouseHeld
  let talk := if right then scene.talk else { scene.talk with npcChatRelease := true }
  if scene.state.health.dead || mouseInterface || x ≥ screenWidth || y ≥ screenHeight ||
      panel.any (·.layout.mouseInterface) then
    return { scene with talk }
  let camera := cameraFor scene.state
  let input : OriginalForestGuideDialogue.Input := {
    mouse := ⟨camera.x + x, camera.y + y, 1, 1⟩, mouseRight := right }
  let result := OriginalDesktopDialogue.Talk.hover scene.state input (OriginalDesktopDialogue.Talk.player scene.state false tileInteraction) talk
  let state := if let some noThrow := result.effects.noThrow then
      { scene.state with throwNoThrow := noThrow.toNat }
    else scene.state
  if !result.effects.closeWindows then return { scene with talk := result.state, state }
  if (localize result.state.text.toKey).isNone then return { scene with talk, state }
  playDialogueSound result.effects
  let scene := scene.finishGuideCraft
  let outerRandom : UnifiedRandom := ⟨result.rng.table, result.rng.inext⟩
  let state := scene.state.withOuterRandom outerRandom
  return { scene with
    state := { state with openStorage := none, throwNoThrow := 0 }
    talk := result.state, talkPortraitFrame := 0, inventoryOpen := false, openSign := none, signEdit := none }

private def Scene.nextSelection (scene : Scene) : Nat :=
  if scene.state.itemUse.itemAnimation == 0 && scene.state.itemUse.itemTime == 0 then
    scene.bufferedSelection.getD scene.selected
  else scene.selected

private def skyMotion (state : OriginalSession.State) : OriginalForestSky.Motion :=
  let header := state.terrain.header
  let wind := (state.forest.bind (·.weather)).map (·.dry.windCurrent)
  { worldSurface := header.surface, visualWind := wind.getD header.windSpeedTarget,
    dayTime := (state.forest.map (·.clock.dayTime)).getD header.dayTime,
    raining := header.raining, eclipse := header.eclipse }

private def Scene.step (scene : Scene) (keys : UInt64) (target : Option Cell)
    (splashReady : Bool) (mouse : Float32 × Float32) (throwControls : OriginalItemThrow.Controls)
    (windGuidHash : Option Int32) : Scene := Id.run do
  let movement := {
    left := pressed keys 0
    right := pressed keys 1
    jump := pressed keys 26
    down := pressed keys 44
  }
  let selected := scene.nextSelection
  -- SkyManager.Update precedes the ambience server and the player update.
  let motion := skyMotion scene.state
  let sky := scene.sky.update { motion }
  let camera := (cameraFor scene.state).skyView
  let viewport : OriginalForestGuideArrow.Viewport := ⟨camera.unscaledPosition, screenWidth, screenHeight⟩
  let state := scene.state.step movement selected (pressed keys 57) target splashReady
    (some mouse) (some ⟨throwControls, scene.selected⟩) windGuidHash (some viewport)
  let sky := Id.run do
    let some forest := state.forest | return sky
    if motion.raining || forest.weatherBoundary.isSome then return sky
    let some request := forest.weather.bind (·.skySpawn) | return sky
    let body := state.player.body
    let center := body.position + ⟨(body.width / 2).toFloat32, (body.height / 2).toFloat32⟩
    let view : OriginalForestSky.SpawnView :=
      { playerCenter := center, camera := (cameraFor state).skyView, worldSurface := motion.worldSurface,
        visualWind := (skyMotion state).visualWind }
    return (sky.spawn request view).getD sky
  let selected := if state.throwStarted then scene.selected else selected
  let bufferedSelection := scene.bufferedSelection.filter (· != selected)
  let existingLids := scene.chestLids.filter fun (index, _) =>
    state.chests[index]?.any (!·.isVacant)
  let chestLids := OriginalChests.updateLids state.openChest existingLids
  let storageGlow := if state.openStorage == scene.state.openStorage then scene.storageGlow else #[]
  let inventoryOpen := if state.health.dead then false
    else scene.inventoryOpen || (scene.state.health.dead && state.mouseItem.isSome)
  return { scene.updateTerrain state with
    tick := scene.tick + 1
    selected
    bufferedSelection
    chestLids
    sky
    storageGlow
    inventoryOpen }

private def variant (x y : Nat) : Nat := (x * 17 + y * 31) % 3

private def foregroundFrame (scene : Scene) (patch : Option FramePatch)
    (x y : Nat) (tile : OriginalWorld.Tile) : Nat × Nat :=
  let preserved := tile.frame.map fun (sx, sy) => (sx.toNat, sy.toNat)
  let frameNumber := scene.state.tileFrameNumbers.get? (x, y)
  let captured := if scene.dirtyFrames.contains (x, y) then none
    else patch.bind fun frames => frames.foreground x y tile
  ((preserved.or captured).orElse fun _ => terrainFrame scene.state.terrain x y tile frameNumber)
    |>.getD (18 + 18 * frameNumber.getD (variant x y), 18)

private def lightAt (terrain : Terrain) (x y : Nat) (wall : Bool) : UInt32 :=
  let depth := y - terrain.header.surface.toUInt64.toNat
  let shadow := if wall then 136 else if depth == 0 then 255 else max 78 (235 - depth * 6)
  let sky : UInt32 := shadow.toUInt32
  if ((terrain.tile? x y).getD default).fullbrightBlock then 0xffffffff
  else (sky <<< 24) ||| (sky <<< 16) ||| (sky <<< 8) ||| 255

private def skyFrame (scene : Scene) (camera : Camera) : OriginalForestNightSky.Frame :=
  let header := scene.state.terrain.header
  let previewColor : OriginalForestSky.Rgba := ⟨0x79, 0xac, 0xde, 0xff⟩
  if header.raining || header.eclipse || header.bloodMoon then
    ⟨⟨previewColor, previewColor, 1⟩, none⟩
  else
    let clock := scene.state.forest.map (·.clock)
    OriginalForestNightSky.frame {
      time := (clock.map (·.time)).getD header.time
      moonPhase := (clock.map (·.moonPhase)).getD header.moonPhase
      worldWidth := header.width
      worldSurface := header.surface
      screenY := OriginalCollision.single camera.y
      screenHeight, screenWidth, dayTime := scene.state.dayTime, moonType := header.moonType
      previousAtmosphere := scene.skyAtmosphere }

private def skyTint (c : OriginalForestSky.Rgba) : UInt32 :=
  (c.r.toUInt32 <<< 24) ||| (c.g.toUInt32 <<< 16) ||| (c.b.toUInt32 <<< 8) ||| c.a.toUInt32

private def drawSky (sky : OriginalForestSky.Sky) (camera : Camera)
    (lighting : OriginalForestSkyLighting.Lighting) (minDepth maxDepth : Float32) :
    IO Unit := do
  let (_, sprites) := sky.draw {
    camera := camera.skyView, color := lighting.color, atmosphere := lighting.atmosphere, minDepth, maxDepth }
  if sprites.isEmpty then return
  premultipliedAlpha true
  try
    for sprite in sprites do
      let source := sprite.source
      let asset := (sprite.atlas.path.drop "Images/".length).toString
      posedSpriteRegion asset source.x.toUInt32 source.y.toUInt32 source.width.toUInt32 source.height.toUInt32
        (skyTint sprite.color) sprite.position.x.toFloat sprite.position.y.toFloat sprite.origin.x.toFloat
        sprite.origin.y.toFloat sprite.scale.toFloat sprite.rotation.toFloat sprite.flipX
  finally premultipliedAlpha false

private def drawBackdrop (camera : Camera) (sky : OriginalForestSky.Sky)
    (frame : OriginalForestNightSky.Frame) (dayTime : Bool) : IO Unit := do
  let lighting := frame.lighting
  let skyColor := if dayTime then 0x79acdeff else skyTint lighting.color
  discard <| originalSprite "Background_0" 0 0 screenWidth screenHeight (color := skyColor)
  if dayTime then
    discard <| originalSprite "Sun" 141 62 46 46
  else if let some moon := frame.moon then
    let asset := (moon.texturePath.drop "Images/".length).toString
    let source := moon.source
    premultipliedAlpha true
    try
      posedSpriteRegion asset source.x.toUInt32 source.y.toUInt32 source.width.toUInt32 source.height.toUInt32
        (skyTint moon.tint) moon.position.x.toFloat moon.position.y.toFloat moon.origin.x.toFloat
        moon.origin.y.toFloat moon.scale.toFloat moon.rotation.toFloat false
    finally premultipliedAlpha false
  -- The surface mountain pass places the ambient depth slices on either side of its texture.
  let mountainDepth : Float32 := 1 / 0.15
  drawSky sky camera lighting mountainDepth (1 / 0.0)
  let start := -((camera.x / 8) % 1024)
  let mountainColor := if dayTime then 0xb9d4efff else skyTint lighting.beforeAtmosphere
  for column in [:3] do
    discard <| originalSprite "Background_7" (start + (column : Int) * 1024) 145 1024 435
      (color := mountainColor)
  drawSky sky camera lighting 5 mountainDepth
  drawSky sky camera lighting 0 5

private def drawWalls (scene : Scene) (camera : Camera)
    (left right top bottom : Nat) : IO Unit := do
  let terrain := scene.state.terrain
  for x in [left:right] do
    for y in [top:bottom] do
      let tile := (terrain.tile? x y).getD default
      if tile.wall == 0 || tile.invisibleWall then continue
      let (dx, dy) := camera.tile x y
      let number := ((scene.state.wallFrames.get? (x, y)).map (·.number)).getD
        (OriginalWallWork.fallbackWallNumber terrain.header.id x y)
      let frame := OriginalWallWork.wallSpriteFrame terrain x y tile.wall number
      let color := if tile.fullbrightWall then 0xffffffff else lightAt terrain x y true
      discard <| originalSprite s!"Wall_{tile.wall}" (dx - 8) (dy - 8) 32 32
        frame.frameX frame.frameY 32 32 (color := color)

private def drawSlope (asset : String) (dx dy : Int) (sx sy : Nat) (shape : UInt8) (color : UInt32) :
    IO Unit := do
  for column in [:8] do
    let px := column * 2
    let rise := if shape == 1 || shape == 4 then px else 14 - px
    let (skip, h) := if shape ≤ 2 then (rise, 16 - rise) else (0, rise + 2)
    discard <| originalSprite asset (dx + px) (dy + skip) 2 h (sx + px) (sy + skip) 2 h (color := color)

private def drawTree (asset : String) (dx dy : Int) (sx sy : Nat) (color : UInt32) : IO Unit := do
  if sy ≥ 198 && sx ≥ 22 then
    let variation := (sy - 198) / 22 % 3
    if sx == 22 then
      discard <| originalSprite "Tree_Tops_0" (dx - 32) (dy - 66) 80 80
        (variation * 82) 0 80 80 (color := color)
    else
      let sourceX := if sx == 44 then 0 else 42
      let atX := if sx == 44 then dx - 24 else dx
      discard <| originalSprite "Tree_Branches_0" atX (dy - 20) 40 40
        sourceX (variation * 42) 40 40 (color := color)
  else
    discard <| originalSprite asset (dx - 2) dy 20 20 sx sy 20 20 (color := color)

private def Scene.chestLidOffset (scene : Scene) (x y sx sy : Nat) : Nat := Id.run do
  let left := x - if sx % 36 == 0 then 0 else 1
  let top := y - if sy % 36 == 0 then 0 else 1
  for (index, ticks) in scene.chestLids do
    if scene.state.chests[index]?.any (fun chest => chest.x == Int.ofNat left && chest.y == Int.ofNat top) then
      return OriginalChests.lidOffset ticks
  return 0

private def drawTileInSolidLayer (id : UInt16) : Bool :=
  [11, 470, 475, 78, 579].contains id || (OriginalTileRules.collision id).solid

private def drawTiles (scene : Scene) (patch : Option FramePatch) (camera : Camera) (solidLayer : Bool)
    (left right top bottom : Nat) : IO Unit := do
  let terrain := scene.state.terrain
  for x in [left:right] do
    for y in [top:bottom] do
      let tile := (terrain.tile? x y).getD default
      let (dx, dy) := camera.tile x y
      if let some id := tile.id then
        if !tile.invisibleBlock && drawTileInSolidLayer id == solidLayer then
          let (sx, sy) := foregroundFrame scene patch x y tile
          let source := s!"Tiles_{id}"
          let color := if tile.actuated then 0xbcbcbcff else lightAt terrain x y false
          if OriginalPlatformFraming.isPlatform id.toNat then
            let inset : Nat := if tile.shape == .halfBlock then 8 else 0
            if let some foot := OriginalPlatformFraming.stairFoot terrain x y then
              discard <| originalSprite source dx (dy + 16) 16 16 foot sy 16 16 (color := color)
            discard <| originalSprite source dx (dy + inset) 16 (16 - inset) sx sy 16 (16 - inset) (color := color)
          else if id == 5 || id == 616 then
            drawTree source dx dy sx sy color
          else if id == 21 || id == 467 then
            let h := if sy == 0 then 16 else 18
            let offset := scene.chestLidOffset x y sx sy
            discard <| originalSprite source dx dy 16 h sx (18 * (sy / 18) + offset) 16 h (color := color)
          else if id == 88 then
            -- TileDrawing.GetTileDrawData wraps the saved horizontal frame after 37 dresser styles.
            let row := sx / 1998
            discard <| originalSprite source dx dy 16 16 (sx % 1998) (sy + row * 36) 16 16
              (color := color)
          else
            match tile.shape with
            | .slope shape => drawSlope source dx dy sx sy shape color
            | .halfBlock =>
              discard <| originalSprite source dx (dy + 8) 16 8 sx sy 16 8 (color := color)
            | .full =>
              let h : Nat := if id == 3 || id == 52 || id == 73 || id == 74 then 20 else 16
              discard <| originalSprite source dx (dy + 16 - (h : Int)) 16 h sx sy 16 h (color := color)

private def drawPlayer (scene : Scene) (camera : Camera) : IO Unit := do
  if scene.state.health.dead then return
  let player := scene.state.player
  let body := player.body
  let x := body.position.x.toInt32.toInt - camera.x - 10
  let y := (body.position.y + body.gfxOffY).toInt32.toInt - camera.y - 14
  let left := player.direction < 0
  let walking := if body.velocity.y != 0 then 5
    else if body.velocity.x != 0 then 6 + scene.tick / 4 % 14 else 0
  let layer (asset : String) (sy : Nat) (color : UInt32) := do
    discard <| originalSprite asset x y 40 56 0 sy 40 56 (color := color) (mirror := left)
  let look := scene.appearance
  let part (index sy : Nat) (color : UInt32) :=
    layer s!"Player_{look.skinVariant}_{index}" sy color
  part 0 0 look.skinColor
  part 1 0 0xfff8e4ff
  part 2 0 look.eyeColor
  layer s!"Player_Hair_{look.hair.toNat + 1}" 0 look.hairColor
  part 3 0 look.skinColor
  part 4 0 look.underShirtColor
  part 6 0 look.shirtColor
  part 11 (walking * 56) look.pantsColor
  part 12 (walking * 56) look.shoeColor
  let animation := scene.state.itemUse.itemAnimation
  let item := (scene.state.equipped scene.selected).map (·.item)
  if animation > 0 then
    if scene.state.combat.weapon == some 24 then
      let use := scene.state.combat.use
      let sx := use.itemLocation.x.toInt32.toInt - camera.x
      let sy := (use.itemLocation.y + body.gfxOffY).toInt32.toInt - camera.y
      posedSprite "Item_24" 0 32 32 0xffffffff sx.toFloat sy.toFloat (if left then 32 else 0) 32
        1 use.itemRotation.toFloat left
      return
    if let some id := item then
      if id == copperPickaxe || id == copperAxe || (OriginalWallWork.Tables.hammerStats id).isSome then
        let degreesPerTick := if id == copperAxe then 6.0 else 7.8
        let degreesPerTick := if (OriginalWallWork.Tables.hammerStats id).isSome then
          170.0 / (max 1 scene.state.itemUse.itemAnimationMax).toFloat else degreesPerTick
        let angle := 100.0 - animation.toFloat * degreesPerTick
        discard <| originalSprite s!"Item_{id}" (if left then x - 8 else x + 22) (y + 12) 23 23
          (fit := true) (mirror := left) (rotation := if left then -angle else angle)
      else if id == 36 || id == 94 || (stableTileForItem id).isSome ||
          (OriginalChestMining.placeFor id).isSome || OriginalLiquidBuckets.isBucket id ||
          (OriginalWallWork.Tables.wallItem id).isSome then
        discard <| originalSprite s!"Item_{id}" (if left then x - 2 else x + 24) (y + 26) 14 14
            (fit := true) (mirror := left)

private def drawSlimes (scene : Scene) (camera : Camera) : IO Unit := do
  for slime in scene.state.combat.slimes do
    if !slime.active then continue
    let x := slime.position.x.toFloat + (slime.width / 2).toFloat - camera.x.toFloat
    let y := slime.position.y.toFloat + slime.height.toFloat + slime.gfxOffY.toFloat - camera.y.toFloat
    if x < -32 || x ≥ screenWidth.toFloat + 32 || y < 0 || y ≥ screenHeight.toFloat + 26 then continue
    let light := lightAt scene.state.terrain (slime.position.x / 16).toUInt32.toNat
      (slime.position.y / 16).toUInt32.toNat false
    let base := (light &&& 0xffffff00) ||| (255 - slime.alpha).toUInt32
    let colored := slime.color.rgba
    let sy := slime.frameY.toNat.toUInt32
    posedSprite "NPC_1" sy 32 26 base x y 16 26 slime.scale.toFloat slime.rotation.toFloat
      (slime.spriteDirection == 1)
    posedSprite "NPC_1" sy 32 26 colored x y 16 26 slime.scale.toFloat slime.rotation.toFloat
      (slime.spriteDirection == 1)

private def drawGhosts (scene : Scene) (camera : Camera) : IO Unit := do
  for ghost in scene.state.combat.ghosts do
    if !ghost.active then continue
    let x := ghost.position.x.toFloat + (ghost.width / 2).toFloat - camera.x.toFloat
    let y := ghost.position.y.toFloat + ghost.height.toFloat + ghost.gfxOffY.toFloat - camera.y.toFloat
    if x < -56 || x ≥ screenWidth.toFloat + 56 || y < -56 || y ≥ screenHeight.toFloat + 56 then continue
    let light := lightAt scene.state.terrain (ghost.position.x / 16).toUInt32.toNat
      (ghost.position.y / 16).toUInt32.toNat false
    let tint := (light &&& 0xffffff00) ||| (255 - ghost.alpha).toUInt32
    let (_, sy, width, height) := ghost.textureFrame
    posedSprite "NPC_316" sy.toUInt32 width.toUInt32 height.toUInt32 tint x y
      (width / 2).toFloat height.toFloat ghost.scale.toFloat ghost.rotation.toFloat (ghost.spriteDirection == 1)

private def drawResidents (scene : Scene) (camera : Camera) : IO Unit := do
  for resident in scene.state.combat.residents do
    if !resident.active then continue
    let center := resident.center
    let x := center.x.toFloat - camera.x.toFloat
    let y := resident.position.y.toFloat + resident.height.toFloat + resident.gfxOffY.toFloat - camera.y.toFloat
    if x < -56 || x ≥ screenWidth.toFloat + 56 || y < -56 || y ≥ screenHeight.toFloat + 56 then continue
    let tint := lightAt scene.state.terrain (center.x / 16).toUInt32.toNat (center.y / 16).toUInt32.toNat false
    let (_, sy, width, height) := resident.textureFrame
    posedSprite resident.kind.textureName sy.toUInt32 width.toUInt32 height.toUInt32 tint x y
      (width / 2).toFloat height.toFloat 1 0 (resident.spriteDirection == 1)

private def drawSkeletronBone (camera : Camera) (wrist direction : OriginalCollision.Vector)
    (reach : Float32) (color : UInt32) : IO OriginalCollision.Vector := do
  let length := (direction.x * direction.x + direction.y * direction.y).toFloat.sqrt.toFloat32
  if length == 0 then return ⟨0, 0⟩
  let offset := ⟨direction.x * (reach / length), direction.y * (reach / length)⟩
  let p := wrist + offset
  let rotation := (Float.atan2 direction.y.toFloat direction.x.toFloat).toFloat32 - 1.57
  posedSprite "Arm_Bone" 0 26 98 color (p.x.toFloat - camera.x.toFloat) (p.y.toFloat - camera.y.toFloat)
    13 49 1 rotation.toFloat false
  return offset

private def drawSkeletron (scene : Scene) (camera : Camera) : IO Unit := do
  for actor in scene.state.combat.actors do
    let some part := actor.skeletron? | continue
    if !part.active then continue
    let center := OriginalSkeletron.Part.center part
    let x := center.x.toFloat - camera.x.toFloat
    let y := center.y.toFloat - camera.y.toFloat
    let tint := lightAt scene.state.terrain (center.x / 16).toUInt32.toNat (center.y / 16).toUInt32.toNat false
    if part.typeId == 35 then
      posedSprite "NPC_35" 0 114 132 tint x y 57 77 1 part.rotation.toFloat false
    else
      let head := scene.state.combat.actors[part.ai1.toUInt32.toNat]?.bind OriginalCombat.Actor.skeletron?
      if let some head := head.filter (·.active) then
        let side := -part.ai0
        let headCenter := OriginalSkeletron.Part.center head
        let wrist : OriginalCollision.Vector := ⟨center.x + 5 * side, part.position.y + 20⟩
        let offset ← drawSkeletronBone camera wrist ⟨headCenter.x - wrist.x + 200 * side, headCenter.y - wrist.y + 130⟩ 92 tint
        let joint := wrist + offset + ⟨offset.x / 2, offset.y / 2⟩
        discard <| drawSkeletronBone camera joint ⟨headCenter.x - joint.x + 50 * side, headCenter.y - joint.y + 80⟩ 60 tint
      posedSprite "NPC_36" 0 58 78 tint x y 29 48 1 part.rotation.toFloat (part.spriteDirection > 0)

private def drawResidentEmotes (scene : Scene) (camera : Camera) : IO Unit := do
  for resident in scene.state.combat.residents do
    let some emote := resident.emote | continue
    if !resident.active then continue
    let offset := OriginalCollision.single (-resident.direction * resident.width) * 0.75
    let x := (resident.center.x + offset - OriginalCollision.single camera.x).toFloat.floor
    let y := (resident.position.y + 2 - OriginalCollision.single camera.y).toFloat.floor
    let age := emote.duration - emote.timeLeft
    let closed := age < 6 || emote.timeLeft < 6
    let mirror := resident.direction != -1
    posedSpriteRegion "Extra_48" (if closed then 0 else 34) 0 34 28 0xffffffff x y 17 28 1 0 mirror
    if !closed then
      let frame := (2 * emote.id) % 8 + (age / 8) % 2
      let row := 1 + emote.id / 4
      let fixedDirection := mirror && (emote.id == 87 || emote.id == 89)
      posedSpriteRegion "Extra_48" (34 * frame).toUInt32 (28 * row).toUInt32 34 28 0xffffffff
        (if fixedDirection then x + 4 else x) y 17 28 1 0 (mirror && !fixedDirection)

private def drawBunnies (scene : Scene) (camera : Camera) : IO Unit := do
  for bunny in scene.state.combat.bunnies do
    if !bunny.active then continue
    let center := bunny.center
    let x := center.x.toFloat - camera.x.toFloat
    let y := bunny.position.y.toFloat + bunny.height.toFloat + bunny.gfxOffY.toFloat - camera.y.toFloat
    if x < -48 || x ≥ screenWidth.toFloat + 48 || y < -40 || y ≥ screenHeight.toFloat + 40 then continue
    let tint := lightAt scene.state.terrain (center.x / 16).toUInt32.toNat (center.y / 16).toUInt32.toNat false
    posedSprite "NPC_46" bunny.frameY.toNat.toUInt32 48 40 tint x y 24 40 1 0 (bunny.spriteDirection == 1)

private def drawBirds (scene : Scene) (camera : Camera) : IO Unit := do
  for bird in scene.state.combat.birds do
    if !bird.active then continue
    let cx := bird.position.x.toFloat + (bird.width / 2).toFloat
    let cy := bird.position.y.toFloat + (bird.height / 2).toFloat
    let x := cx - camera.x.toFloat
    let y := cy + (bird.height / 2).toFloat + bird.gfxOffY.toFloat - camera.y.toFloat
    if x < -30 || x ≥ screenWidth.toFloat + 30 || y < -24 || y ≥ screenHeight.toFloat + 24 then continue
    let tint := lightAt scene.state.terrain (cx / 16).toUInt64.toNat (cy / 16).toUInt64.toNat false
    let (_, sy, width, height) := bird.textureFrame
    posedSprite bird.kind.textureName sy.toUInt32 width.toUInt32 height.toUInt32 tint x y
      (width / 2).toFloat height.toFloat 1 bird.rotation.toFloat (bird.spriteDirection == 1)

private def drawSnails (scene : Scene) (camera : Camera) : IO Unit := do
  for snail in scene.state.combat.snails do
    if !snail.active then continue
    let center := snail.center
    let x := center.x - OriginalCollision.single camera.x
    let y := snail.position.y + OriginalCollision.single snail.height - OriginalCollision.single camera.y
      + ((-120 : Float32) * snail.scale / 6 + 4 + 10 * snail.scale + snail.gfxOffY)
    if x < -30 || x > screenWidth.toFloat32 + 30 || y < -20 || y > screenHeight.toFloat32 + 20 then continue
    let tint := lightAt scene.state.terrain (center.x / 16).toUInt32.toNat (center.y / 16).toUInt32.toNat false
    posedSprite "NPC_359" snail.frameY.toNat.toUInt32 30 20 tint x.toFloat y.toFloat
      15 10 snail.scale.toFloat snail.rotation.toFloat (snail.spriteDirection == 1)

private def drawStab (scene : Scene) (camera : Camera) : IO Unit := do
  for slot in scene.state.combat.projectiles do
    let .stab stab := slot | continue
    if !stab.active then continue
    let center := stab.center
    let x := center.x.toFloat - camera.x.toFloat
    let y := center.y.toFloat - camera.y.toFloat
    let alpha := (255 - stab.alpha).toNat.toUInt32
    let rotation := stab.rotation - 0.7853981852531433 * Float32.ofInt stab.spriteDirection
    posedSprite "Projectile_938" 0 32 32 (0xffffff00 ||| alpha) x y 16 16 1 rotation.toFloat
      (stab.spriteDirection == -1)

private def drawGuideArrows (scene : Scene) (camera : Camera) : IO Unit := do
  for slot in scene.state.combat.projectiles do
    let .guideArrow arrow := slot | continue
    let some draw := OriginalForestGuideArrow.draw arrow camera.skyView.unscaledPosition | continue
    let x := draw.position.x.toFloat
    let y := draw.position.y.toFloat
    if x < -32 || x > screenWidth.toFloat + 32 || y < -32 || y > screenHeight.toFloat + 32 then continue
    let tint := lightAt scene.state.terrain
      ((arrow.position.x + 5) / 16).toUInt32.toNat ((arrow.position.y + 5) / 16).toUInt32.toNat false
    posedSpriteRegion "Projectile_1" draw.source.x.toNat.toUInt32 draw.source.y.toNat.toUInt32
      draw.source.w.toNat.toUInt32 draw.source.h.toNat.toUInt32 tint x y draw.origin.x.toFloat draw.origin.y.toFloat
      draw.scale.x.toFloat draw.rotation.toFloat draw.flipX

private def drawGuideDust (scene : Scene) (camera : Camera) : IO Unit := do
  for dust in scene.state.combat.guideDust.qsort (·.slot < ·.slot) do
    let x := dust.position.x.toFloat - camera.x.toFloat
    let y := dust.position.y.toFloat - camera.y.toFloat
    if x < -8 || x > screenWidth.toFloat + 8 || y < -8 || y > screenHeight.toFloat + 8 then continue
    let light := lightAt scene.state.terrain ((dust.position.x.toFloat + 4).toUInt64.toNat / 16)
      ((dust.position.y.toFloat + 4).toUInt64.toNat / 16) false
    let (base, overlay) := dust.drawColors light
    let draw := fun color => posedSpriteRegion "Dust" dust.frame.x.toNat.toUInt32 dust.frame.y.toNat.toUInt32
      8 8 color x y 4 4 dust.scale.toFloat dust.rotation.toFloat false
    draw base
    if overlay != 0 then draw overlay

private def drawGravestones (scene : Scene) (camera : Camera) : IO Unit := do
  for slot in scene.state.combat.projectiles do
    let .gravestone grave := slot | continue
    if grave.timeLeft == 0 then continue
    let x := grave.position.x.toFloat + 12 - camera.x.toFloat
    let y := grave.position.y.toFloat + 12 - camera.y.toFloat
    if x < -32 || x ≥ screenWidth.toFloat + 32 || y < -32 || y ≥ screenHeight.toFloat + 32 then continue
    let (width, height) : UInt32 × UInt32 := match grave.projectileType with
      | 43 | 528 => (26, 30)
      | 531 => (28, 32)
      | _ => (32, 32)
    let tint := lightAt scene.state.terrain (grave.position.x / 16).toUInt32.toNat
      (grave.position.y / 16).toUInt32.toNat false
    posedSprite s!"Projectile_{grave.projectileType}" 0 width height tint x y
      (width.toNat.toFloat / 2) (height.toNat.toFloat / 2) 1 grave.rotation.toFloat false

private def vitalIcon (amount : Float32) (heart := false) : Nat × UInt32 :=
  let amount := min 1 (max 0 amount)
  let shade := (30 + 225 * amount).toUInt32
  let alpha := if heart then (shade.toNat.toFloat * 0.9).toUInt64.toUInt32 else shade
  let color := (shade <<< 24) ||| (shade <<< 16) ||| (shade <<< 8) ||| alpha
  ((22 * (0.75 + amount / 4)).toUInt32.toNat, color)

private def drawVitals (scene : Scene) (camera : Camera) : IO Unit := do
  let health := scene.state.health
  let goldHearts := (health.statLifeMax - 400).toNat / 5
  let perHeart : Float32 := if goldHearts > 0 then Float32.ofInt health.statLifeMax / 20 else 20
  let hearts := (Float32.ofInt health.statLifeMax2 / perHeart).toUInt32.toNat
  let left := (screenWidth : Int) - 300
  let label := s!"Life: {max 0 health.statLife}/{health.statLifeMax2}"
  let labelWidth ← textWidth label 16
  text label (left + (min 10 hearts * 13 : Nat) - (labelWidth / 2 : Nat)) 6 16 0xffffffff
  premultipliedAlpha true
  try
    for i in [:hearts] do
      let (size, color) := vitalIcon ((Float32.ofInt health.statLife - i.toFloat32 * perHeart) / perHeart) true
      let shift := (22 - size : Nat) / 2
      discard <| originalSprite (if i < goldHearts then "Heart2" else "Heart")
        (left + (26 * (i % 10) + shift : Nat)) (32 + (26 * (i / 10) + shift : Nat)) size size (color := color)
    if !health.dead && health.breath < health.breathMax then
      let body := scene.state.player.body
      let x := body.position.x.toInt32.toInt + (body.width / 2 : Nat) - camera.x - 125
      let y := (body.position.y + body.gfxOffY).toInt32.toInt - camera.y + 32 +
        (if scene.inventoryOpen then (body.height : Int) - 20 else -100)
      for i in [:health.breathMax.toNat / 20] do
        let (size, color) := vitalIcon (Float32.ofInt (health.breath - (20 * i : Nat)) / 20)
        discard <| originalSprite "Bubble" (x + (26 * (i % 10) : Nat))
          (y + (26 * (i / 10) + (22 - size) / 2 : Nat)) size size (color := color)
  finally premultipliedAlpha false
  if !health.dead then
    let buffs := health.buffType.filter fun id => id == 24 || id == 48
    let y := if scene.inventoryOpen then craftTop - 57 else 76
    for i in [:buffs.size] do
      discard <| originalSprite s!"Buff_{buffs[i]!}" (32 + (38 * i : Nat)) y 32 32

private def drawDeath (health : OriginalPlayerLiquidHealth.Health) : IO Unit := do
  if !health.dead then return
  let fade := min 255 (health.deadTime.toNat * 2)
  let red := (fade * 9 / 10).toUInt32
  let gray := (fade / 2).toUInt32
  let alpha := (fade * 4 / 10).toUInt32
  let color := (red <<< 24) ||| (gray <<< 16) ||| (gray <<< 8) ||| alpha
  let center (label : String) (y : Nat) (scale : Float) (tint : UInt32 := color) :=
    deathText label (screenWidth / 2).toUInt32 y.toUInt32 scale tint
  let y := screenHeight / 2 - 60
  center "You were slain..." y 1
  let seconds := 1 + health.respawnTimer.toNat / 60
  if health.lostCoins > 0 then
    let coins := (#[74, 73, 72, 71] : Array Nat).filterMap fun id =>
      let n := (health.lostCoins / 100 ^ (id - 71)) % 100
      if n == 0 then none else some s!"{n} {#["copper", "silver", "gold", "platinum"][id - 71]!}"
    center s!"Dropped {String.intercalate " " coins.toList}" (y + 50) 0.7
  let skip := health.deadTime ≥ OriginalPlayerLiquidHealth.respawnSkipDelay
  let offset := if health.lostCoins > 0 then 24 else 0
  if skip then
    let amount := min 1 ((health.deadTime - OriginalPlayerLiquidHealth.respawnSkipDelay + 1).toNat.toFloat32 / 60)
    center "Press Space to respawn" (y + 60 + offset) 0.7 (OriginalLiquidRender.scaleColor color amount)
  if health.respawnTimer > 1 then
    center s!"Respawning in {seconds}" (y + (if skip then 104 else 70) + offset) 0.7

private def drawItemSprite (stack : OriginalItems.Stack) (x y : Int) (size : Nat) : IO Unit := do
  let asset := s!"Item_{stack.item}"
  if stack.item != 23 then
    discard <| originalSprite asset x y size size (fit := true)
    return
  -- Gel draws an alpha-175 base followed by the item's color in the original batch.
  premultipliedAlpha true
  try
    discard <| originalSprite asset x y size size (fit := true) (color := 0x50505050)
    discard <| originalSprite asset x y size size (fit := true) (color := stack.color.getD 0x0050ff64)
  finally premultipliedAlpha false

private def drawStack (stack : OriginalItems.Stack) (x y size : Nat) : IO Unit := do
  drawItemSprite stack (x + 8 : Nat) (y + 8 : Nat) (size - 16)
  if stack.count > 1 then
    let label := toString stack.count
    let width ← textWidth label 13
    let left := x + size - width - 4
    text label (left + 1 : Nat) (y + size - 14 : Nat) 13 0x000000ff
    text label left (y + size - 15 : Nat) 13 0xffffffff

private def hueChannel (hue : Float) : UInt32 :=
  let h := if hue < 0 then hue + 1 else if hue > 1 then hue - 1 else hue
  let rgb := if 6 * h < 1 then 6 * h else if 2 * h < 1 then 1
    else if 3 * h < 2 then 6 * (2 / 3 - h) else 0
  let value := rgb * 255
  let lower := value.floor.toUInt32
  let fraction := value - value.floor
  if fraction > 0.5 || (fraction == 0.5 && lower % 2 == 1) then lower + 1 else lower

private def slotGlowColor (glows : Array (Nat × Float32 × Nat))
    (index tick : Nat) (slot : Option OriginalItems.Stack) (base : UInt32) : Option UInt32 := do
  guard (slot.any (fun stack => !stack.favorite && stack.count > 0))
  let (_, hue, expires) ← glows.find? (·.1 == index)
  guard (expires > tick)
  let timer : Float32 := (min (expires - tick) 300).toFloat32 / 300
  let amount := timer * timer / 2
  let blend (shift channel : UInt32) : UInt32 :=
    let background := ((base >>> shift) &&& 255).toNat.toFloat32
    (background + (channel.toNat.toFloat32 - background) * amount).toUInt32
  let h := hue.toFloat
  return (blend 24 (hueChannel (h + 1 / 3)) <<< 24) |||
    (blend 16 (hueChannel h) <<< 16) ||| (blend 8 (hueChannel (h - 1 / 3)) <<< 8) ||| 255

private def drawInventory (scene : Scene) (mouseX mouseY : Nat) : IO Unit := do
  let inventory : OriginalItems.Inventory := scene.state.inventory
  let count := if scene.inventoryOpen then inventory.size else hotbarSize
  for index in [:count] do
    let x := inventoryInset + index % hotbarSize * slotStride
    let y := inventoryInset + index / hotbarSize * slotStride
    let selected := index == scene.selected
    let slot := (inventory[index]?.join).filter (·.count > 0)
    let glow := slotGlowColor scene.inventoryGlow index scene.tick slot 0x3f4197ff
    let skin := if glow.isSome then "Inventory_Back13"
      else if selected then "Inventory_Back20"
      else if slot.any (·.favorite) then "Inventory_Back10"
      else if scene.inventoryOpen && index < hotbarSize then "Inventory_Back9"
      else "Inventory_Back"
    discard <| originalSprite skin x y slotSize slotSize (color := glow.getD 0xffffffff)
    if index < hotbarSize then
      text (toString ((index + 1) % 10)) (x + 4 : Nat) (y + 2 : Nat) 11 0xffffffe0
    if let some stack := slot then drawStack stack x y slotSize
  if !scene.inventoryOpen then return
  text "Coins" coinLeft (coinTop - 22 : Nat) 14 0xffffffff
  text "Ammo" (coinLeft + sideSlotStep : Nat) (coinTop - 22 : Nat) 14 0xffffffff
  for index in [:scene.state.coinAndAmmo.size] do
    let x := coinLeft + index / 4 * sideSlotStep
    let y := coinTop + index % 4 * sideSlotStep
    let slot := scene.state.coinAndAmmo[index]?.join
    let glow := slotGlowColor scene.inventoryGlow (inventory.size + index) scene.tick slot 0x3f4197ff
    let skin := if glow.isSome then "Inventory_Back13"
      else if index < 4 then "Inventory_Back3" else "Inventory_Back4"
    discard <| originalSprite skin x y sideSlotSize sideSlotSize (color := glow.getD 0xffffffff)
    if let some stack := slot then drawStack stack x y sideSlotSize
  if scene.state.openStorage.isNone then
    let asset := if scene.inventorySortAt mouseX mouseY then "UI/Sort_1" else "UI/Sort_0"
    discard <| originalSprite asset inventorySortLeft inventorySortTop inventorySortSize inventorySortSize

private def drawStorage (scene : Scene) (mouseX mouseY : Nat) : IO Unit := do
  let some storage := scene.state.openStorage | return
  let offset := scene.chestRow * hotbarSize
  let limit := chestRows * hotbarSize
  let (name, slots, skin, showFavorites, base) ← match storage with
    | .chest index =>
      let some chest := scene.state.chests[index]? | return ()
      let name := OriginalStorageRename.title scene.rename index chest.name (chestRenameTile scene.state.terrain chest)
      pure ((if name.isEmpty && !scene.rename.editChest then "Chest" else name),
        (chest.items.extract offset (offset + limit)).map (·.bind OriginalChests.stack?),
        "Inventory_Back5", false, 0x683434ff)
    | .bank furniture =>
      let kind := furniture.kind
      pure (kind.name, (scene.state.banks.items kind).extract offset (offset + limit),
        "Inventory_Back2", kind.keepsFavorites, 0x823e66ff)
  text name chestLeft (craftTop - 21 : Nat) 17 0xffffffff
  for (action, index) in storageActions.zipIdx do
    let hovering := storageActionAt mouseX mouseY == some action
    text action.label storageActionLeft (craftTop + storageActionHeight * index + 3)
      (if hovering then 19 else 17) (if hovering then 0xffe880ff else 0xffffffff)
  if scene.state.openChest.isSome then
    let name := if scene.rename.editChest then OriginalStorageRename.Data.saveLabel
      else OriginalStorageRename.Data.renameLabel
    let hovered := scene.renameButtonAt mouseX mouseY
    text name storageActionLeft (craftTop + storageActionHeight * storageActions.size + 3)
      (if hovered then 19 else 17) (if hovered then 0xffe880ff else 0xffffffff)
    if scene.rename.editChest then
      let hovered := scene.renameCancelAt mouseX mouseY
      text OriginalStorageRename.Data.cancelLabel storageActionLeft
        (craftTop + storageActionHeight * (storageActions.size + 1) + 3)
        (if hovered then 19 else 17) (if hovered then 0xffe880ff else 0xffffffff)
  for index in [:slots.size] do
    let x := chestLeft + chestStep (index % hotbarSize)
    let y := craftTop + chestStep (index / hotbarSize)
    let slot := slots[index]?.join
    let glow := slotGlowColor scene.storageGlow (offset + index) scene.tick slot base
    let asset := if glow.isSome then "Inventory_Back13"
      else if showFavorites && slot.any (·.favorite) then "Inventory_Back19" else skin
    discard <| originalSprite asset x y chestSlotSize chestSlotSize (color := glow.getD 0xffffffff)
    if let some stack := slot then drawStack stack x y chestSlotSize

private def drawCrafting (scene : Scene) (recipes : Array Nat)
    (mouseX mouseY : Nat) : IO Unit := do
  if !scene.inventoryOpen then return
  let hovering := nearbyToggleAt mouseX mouseY
  let texture : Nat := (if scene.nearbyCrafting then 0 else 2) + if hovering then 1 else 0
  discard <| originalSprite s!"UI/ChestCraft_{texture}" nearbyToggleLeft nearbyToggleTop nearbyToggleSize nearbyToggleSize
  if hovering then
    let state := if scene.nearbyCrafting then "On" else "Off"
    text s!"Craft from nearby chests: {state}" (nearbyToggleLeft + 34 : Nat) (nearbyToggleTop - 12 : Nat) 15 0xffffffff
  if recipes.isEmpty then return
  if scene.state.openStorage.isNone then text "Crafting" inventoryInset (craftTop - 23 : Nat) 19 0xffffffff
  for row in [:craftSlots] do
    let some index := recipes[scene.recipeScroll + row]? | break
    let some recipe := catalog.recipes[index]? | continue
    let y := craftTop + slotStride * row
    let selected := scene.recipeFocus == some index
    discard <| originalSprite (if selected then "Inventory_Back20" else "Inventory_Back")
      inventoryInset y slotSize slotSize
    drawStack recipe.output inventoryInset y slotSize
    if selected then
      let left := scene.craftDetailsLeft
      let columns := max 1 ((screenWidth - left) / slotStride)
      let rows := (recipe.ingredients.size + columns - 1) / columns
      let top := min y (screenHeight - rows * slotStride - 26)
      text (OriginalRecipeCatalog.itemName recipe.create) left top 17 0xffffffff
      for i in [:recipe.ingredients.size] do
        let ingredient := recipe.ingredients[i]!
        let x := left + (i % columns) * slotStride
        let y := top + 24 + (i / columns) * slotStride
        discard <| originalSprite "Inventory_Back" x y slotSize slotSize
        drawStack (.ofItem ingredient.item.toUInt16 ingredient.stack) x y slotSize
        if inside mouseX mouseY x y slotSize slotSize then
          let entry := (catalog.lookups[index]?.getD #[])[i]?
          let name := if let some e := entry then
              if catalog.isGroupId e.id then OriginalRecipeCatalog.groupName (e.id - catalog.fakeItemIdOffset)
              else OriginalRecipeCatalog.itemName ingredient.item
            else OriginalRecipeCatalog.itemName ingredient.item
          let width ← textWidth name 15
          let tx := min (mouseX + 14) (screenWidth - width - 12)
          let ty := min (mouseY + 14) (screenHeight - 25)
          rect tx ty (width + 10) 22 0x141827eb
          text name (tx + 5 : Nat) (ty + 2 : Nat) 15 0xffffffff

private def drawGuideMaterial (scene : Scene) (localize : ResidentText) : IO Unit := do
  let some craft := scene.guideCraft | return
  discard <| originalSprite "Inventory_Back" guideSlotLeft guideSlotTop guideSlotSize guideSlotSize
  if let some material := craft.guideItem then
    drawStack material guideSlotLeft guideSlotTop guideSlotSize
  else if let some hint := localize "LegacyInterface.24" then
    text hint (guideSlotLeft + 50 : Nat) (guideSlotTop + 12 : Nat) 18 0xffffffff

private def draw (scene : Scene) (patch : Option FramePatch) (camera : Camera)
    (exportStatus : Option String) (mouseX mouseY : Nat) (recipes : Array Nat)
    (waterfalls : OriginalWaterfallDraw.Output) (time : Float)
    (sky : OriginalForestNightSky.Frame) (residentPanel : Option ResidentPanel)
    (localize : ResidentText) : IO Unit := do
  beginDrawing (if scene.state.dayTime then 0x77a9d8ff else skyTint sky.lighting.color)
  drawBackdrop camera scene.sky sky scene.state.dayTime
  scene.liquidRenderer.composite camera.viewport false
  let left := camera.x.toNat / 16 - 2
  let right := (camera.x.toNat + screenWidth) / 16 + 3
  let top := camera.y.toNat / 16 - 2
  let bottom := (camera.y.toNat + screenHeight) / 16 + 3
  drawWalls scene camera left right top bottom
  drawTiles scene patch camera false left right top bottom
  OriginalDesktopWaterfall.draw camera.viewport waterfalls time
  scene.liquidRenderer.drawBelowSolids camera.viewport scene.state.terrain
    (fun x y => lightAt scene.state.terrain x y false)
  drawTiles scene patch camera true left right top bottom
  for hit in scene.state.miningHits.entries do
    let (x, y) := camera.tile hit.cell.x hit.cell.y
    if x ≥ -16 && x < screenWidth && y ≥ -16 && y < screenHeight && hit.damage > 0 then
      discard <| originalSprite "TileCracks" x y 16 16 (min 3 (hit.damage / 25) * 18) 18 16 16
  for hit in scene.state.swapHits.entries do
    let (x, y) := camera.tile hit.cell.x hit.cell.y
    if x ≥ -16 && x < screenWidth && y ≥ -16 && y < screenHeight && hit.damage > 0 then
      discard <| originalSprite "TileCracks" x y 16 16 (min 3 (hit.damage / 25) * 18) 18 16 16
  for item in scene.state.worldItems do
    let some drop := item | continue
    let x := drop.position.x.toInt32.toInt - camera.x
    let y := drop.position.y.toInt32.toInt - camera.y
    if x ≥ -16 && x < screenWidth && y ≥ -16 && y < screenHeight then
      drawItemSprite drop.stack x y 16
  drawSlimes scene camera
  drawGhosts scene camera
  drawResidents scene camera
  drawSkeletron scene camera
  drawBunnies scene camera
  drawBirds scene camera
  drawSnails scene camera
  drawPlayer scene camera
  drawStab scene camera
  drawGuideArrows scene camera
  drawGravestones scene camera
  scene.liquidRenderer.composite camera.viewport true
  drawGuideDust scene camera
  drawResidentEmotes scene camera
  drawVitals scene camera
  drawInventory scene mouseX mouseY
  drawStorage scene mouseX mouseY
  drawCrafting scene recipes mouseX mouseY
  drawGuideMaterial scene localize
  if let some panel := residentPanel then
    OriginalDesktopDialogue.draw panel.layout 1
  else if let some panel ← scene.signPanel then
    panel.draw mouseX mouseY scene.tick
  else if let some origin := scene.signUnderMouse mouseX mouseY then
    let (x, y) := camera.tile origin.x origin.y
    let body := scene.state.player.body
    let mirror := OriginalCollision.single (origin.x * 16 + 16 : Nat) >
      body.position.x + OriginalCollision.single body.width
    let x := x + 16 + if mirror then -40 else 8
    discard <| originalSprite "Chat2" x (y - 22) 32 28 (mirror := mirror)
  drawDeath scene.state.health
  if scene.inventorySortAt mouseX mouseY then
    text "Sort Inventory" (mouseX + 14 : Nat) (mouseY + 14 : Nat) 15 0xffffffff
  if let some status := exportStatus then
    let width ← textWidth status 15
    rect 16 (screenHeight - 37 : Nat) (width + 20) 27 0x141827db
    text status 26 (screenHeight - 31 : Nat) 15 0xffffffff
  if let some (notice, untilTick) := scene.bossNotice then
    if scene.tick < untilTick then
      text notice 18 (screenHeight - 68 : Nat) 18 0xaf4bffff
  if let some item := scene.state.mouseItem then
    drawStack item mouseX mouseY 48
  if let some keyboard := scene.rename.keyboard then
    let panel ← OriginalDesktopRename.panel screenWidth screenHeight keyboard (renamePoint mouseX mouseY)
    panel.draw keyboard.drawnFrames
  endDrawing

private def saveCopy (path : System.FilePath) (write : IO Unit) : IO String := do
  let name := path.fileName.getD path.toString
  try
    write
    return s!"Saved {name}"
  catch error =>
    IO.eprintln s!"Could not save {path}. {error}"
    return match error with
      | .alreadyExists .. => s!"{name} already exists"
      | _ => s!"Could not save {name}"

private def gainedStack (before after : OriginalItems.Inventory) : Bool :=
  (before.zip after).any fun (old, current) =>
    (current.map (·.count)).getD 0 > (old.map (·.count)).getD 0

/-- An independent signed 32-bit seed for the native GUID-hash stream. -/
private def windHash : IO Int32 := do
  let bytes ← IO.getRandomBytes 4
  let mut bits : UInt32 := 0
  for i in [:4] do
    bits := bits ||| (bytes[i]!.toUInt32 <<< (8 * i).toUInt32)
  return Int32.ofUInt32 bits

private def runLoop (initial : OriginalSession.State) (patch : Option FramePatch)
    (exportWorld : Option (Archive × System.FilePath))
    (player : Option OriginalPlayerFile.Archive) (exportPlayer : Option System.FilePath)
    (residentResources : Option ResidentResources) : IO Unit := do
  let dirtyFrames := (patch.map (·.changedCells initial.terrain)).getD #[] |>.foldl
    (fun dirty (x, y) => markFrameNeighbors dirty x y) {}
  let mut scene : Scene := {
    state := initial
    dirtyFrames
    appearance := (player.map (·.appearance)).getD default
  }
  scene := scene.updateTerrain initial
  let skyblockLowTiles := OriginalDesktopLiquid.skyblockLowTilesAtLoad initial.terrain
  let mut accumulator := 0.0
  let mut sortHovered := false
  let mut pendingCursorThrow := false
  let mut insertedFixture := false
  let mut loggedVictory := false
  let mut loggedPickup := false
  let playerName := (player.map OriginalPlayerFile.Archive.name).getD "Player"
  let mut exportStatus :=
    match exportWorld.isSome, exportPlayer.isSome with
    | true, true => some "F5  Save World and Character Copies"
    | true, false => some "F5  Save World Copy"
    | false, true => some "F5  Save Character Copy"
    | false, false => none
  repeat
    if ← shouldClose then break
    let keys ← originalInput
    let mouseX := (← Desktop.mouseX).toNat
    let mouseY := (← Desktop.mouseY).toNat
    let oldStorage := scene.state.openStorage
    let oldInventory := scene.state.carriedItems
    let oldCursor := scene.state.mouseItem
    let oldSign := scene.openSign
    let wasDead := scene.state.health.dead
    let nearbyCrafting := scene.nearbyCrafting
    let wasRenaming := scene.rename.keyboard.isSome
    let wasEditingSign := scene.signEdit.isSome
    let focused ← OriginalDesktopLiquid.windowFocused
    scene := { scene with splitClock := scene.splitClock.beginDraw }
    let mouseHeld := pressed keys rightMouseHeld || pressed keys 57
    if !mouseHeld then scene := { scene with activeCraft := none, focusedOnMouseDown := false }
    let signPanel ← scene.signPanel
    let pointerInSign := signPanel.any (fun panel => panel.contains mouseX mouseY)
    let pointerInTalk := residentResources.any fun resources =>
      (scene.residentPanel resources.fonts (scene.localize resources playerName) keys mouseX mouseY).any
        (·.layout.mouseInterface)
    let (interacted, unlocked) ← if scene.state.health.dead then pure (scene, false)
      else if wasRenaming then scene.controlRenamePointer keys mouseX mouseY
      else if pressed keys 33 && scene.talk.talkNPC ≥ 0 then
        pure (← ({ scene with inventoryOpen := false } : Scene).closeTalk, false)
      else if pointerInTalk then pure (scene, false)
      else do
        match ← scene.controlSign signPanel keys mouseX mouseY with
        | some next => pure (next, false)
        | none =>
          if wasEditingSign || pointerInSign then pure (scene, false)
          else
            let (controlled, unlocked) := (scene.controlInventory keys mouseX mouseY).interactStorage keys mouseX mouseY
            pure (← controlled.openRenameAt keys mouseX mouseY, unlocked)
    scene := interacted
    let renameActive := wasRenaming || scene.rename.keyboard.isSome
    let editingSign := wasEditingSign || scene.signEdit.isSome
    let playKeys := if renameActive || editingSign then 0 else keys
    pendingCursorThrow := !renameActive && !editingSign && !pointerInSign && !pointerInTalk && (pendingCursorThrow ||
      (pressed keys 4 && scene.inventoryOpen && scene.state.mouseItem.isSome &&
        !scene.inventoryUnderMouse mouseX mouseY))
    let inventorySortHovered := scene.inventorySortAt mouseX mouseY
    let hovered := inventorySortHovered ||
      (scene.state.openStorage.isSome && storageActionAt mouseX mouseY == some .sortItems)
    if !renameActive && ((hovered && !sortHovered) || (inventorySortHovered && pressed keys 3)) then sound menuTickSound
    sortHovered := hovered
    if unlocked then sound unlockSound
    if pressed playKeys 3 && storageActionAt mouseX mouseY == some .restock &&
        oldStorage.isSome && gainedStack oldInventory scene.state.carriedItems then sound pickupSound
    if pressed playKeys rightMouseHeld && !pressed playKeys 3 &&
        (scene.state.mouseItem.map (·.count)).getD 0 > (oldCursor.map (·.count)).getD 0 then
      sound menuTickSound
    let mut collected := false
    accumulator := min 0.1 (accumulator + (← frameTime))
    if accumulator ≥ tickSeconds && !scene.state.health.dead then
      let date ← localDeathDate
      let state := { scene.state with contactDeathText := { scene.state.contactDeathText with date } }
      scene := { scene with state }
    while accumulator ≥ tickSeconds do
      let camera := cameraFor scene.state
      let mouseInterface := renameActive || editingSign || pointerInSign || pointerInTalk ||
        scene.inventoryUnderMouse mouseX mouseY
      let target := if mouseInterface then none else camera.target mouseX mouseY
      let mouse := (OriginalCollision.single (camera.x + mouseX), OriginalCollision.single (camera.y + mouseY))
      let bucketHeld := (scene.state.equipped scene.nextSelection).any (OriginalLiquidBuckets.isBucket ·.item)
      let splashReady ← if bucketHeld && pressed playKeys 57 && target.isSome then bucketSplashReady else pure false
      let actionKeys := if pointerInSign || pointerInTalk then playKeys &&& ~~~((1 : UInt64) <<< 57) else playKeys
      let windGuidHash ← if !scene.state.terrain.header.raining && scene.state.forest.any (·.needsWindHash) then
          some <$> windHash else pure none
      if pressed actionKeys 57 && !insertedFixture then
        insertedFixture := true
        let position := scene.state.player.body.position + ⟨23, -23⟩
        let head : OriginalForestOldManCurse.Part := {
          slot := 198, typeId := 35, position, width := 80, height := 102,
          life := 1, lifeMax := 4400, damage := 32, defense := 10, aiStyle := 11, ai0 := 1, timeLeft := 750 }
        let state := { scene.state with
          combat := scene.state.combat.setActor 198 (.skeletronPart head)
          health := { scene.state.health with statLife := 60 } }
        scene := { scene with state }
      scene := scene.step actionKeys target splashReady mouse {
        controlThrow := pressed playKeys 21
        playerInventory := scene.inventoryOpen
        mouseRight := pressed playKeys rightMouseHeld || pendingCursorThrow
        mouseRightRelease := pendingCursorThrow
        mouseInterface } windGuidHash
      if scene.state.combat.skeletronDefeated && !loggedVictory then
        loggedVictory := true
        let items := scene.state.worldItems.filterMap (·.map (·.stack))
        IO.println s!"Fixture victory: {repr (items.map fun item => (item.item, item.count))}"
      if loggedVictory && !loggedPickup &&
          scene.state.inventory.any (fun item => item.any (·.item == 188)) then
        loggedPickup := true
        let pots := scene.state.inventory.filterMap (·.filter (·.item == 188))
        IO.println s!"Fixture pickup: {pots.foldl (fun n s => n + s.count) 0} healing potions, {scene.state.health.statLife} life"
      scene ← scene.checkTalkRange
      if scene.state.combat.oldManRetired || scene.state.combat.skeletronRoared then sound skeletronRoarSound
      pendingCursorThrow := false
      scene := { scene with
        liquidRenderer := scene.liquidRenderer.update focused
        waterfallRenderer := scene.waterfallRenderer.update }
      if scene.state.healthEvents.any (fun | .died _ => true | _ => false) then
        sound playerDeathSound
      else if scene.state.healthEvents.any (fun | .lavaHit _ | .npcHit _ => true | _ => false) then
        sound playerHitSound
      collected := collected || scene.state.collected
      if let some splash := scene.state.bucketSplash then
        if splash.pickupBefore then sound pickupSound
        if let some pitch := splash.pitchDraw then
          let camera := cameraFor scene.state
          let dx := (splash.x - camera.x - (screenWidth / 2 : Nat)).toFloat
          let dy := (splash.y - camera.y - (screenHeight / 2 : Nat)).toFloat
          let volume := max 0 (1 - (dx * dx + dy * dy).sqrt / 2500)
          let pan := max (-1) (min 1 (dx / 960))
          playBucketSplash (pitch.toFloat * 0.01) volume pan
        if splash.pickupAfter then sound pickupSound
      accumulator := accumulator - tickSeconds
    let jumpHeld := pressed playKeys 26
    let health := scene.state.health
    if health.dead && health.deadTime ≥ OriginalPlayerLiquidHealth.respawnSkipDelay &&
        jumpHeld && !scene.respawnJumpHeld then
      scene := { scene with state := { scene.state with health := { health with respawnTimer := 1 } } }
    scene := { scene with respawnJumpHeld := jumpHeld }
    scene ← scene.advanceRename (pressed keys 34) focused
    if let some origin := scene.openSign then
      if !scene.signInReach origin then
        scene ← scene.closeSign
      else if focused then
        if let some edit := scene.signEdit then
          let signEdit ← edit.advance (pressed keys 34)
          scene := { scene with signEdit }
    if !renameActive && scene.inventoryOpen && !scene.state.health.dead then
      scene ← scene.controlGuideSlot keys mouseX mouseY
      if !pointerInTalk then scene := scene.controlCrafting keys mouseX mouseY
    if oldStorage != scene.state.openStorage then
      sound (if scene.state.openStorage.isNone then chestCloseSound
        else if oldStorage.isNone then chestOpenSound else menuTickSound)
    if nearbyCrafting != scene.nearbyCrafting then sound menuTickSound
    let inventory := scene.state.inventory
    if collected then sound pickupSound
    if pressed keys 6 then
      let mut results := []
      if let some (archive, path) := exportWorld then
        let signs := if scene.state.signsChanged then some scene.state.signs else none
        results := [← saveCopy path (archive.exportCopy scene.state.terrain path (some scene.state.chests) signs
          scene.state.saveProgress)]
      if let (some character, some path) := (player, exportPlayer) then
        results := results ++ [← saveCopy path
          (character.exportCopy inventory path scene.state.mouseItem scene.state.coinAndAmmo scene.state.banks
            (some scene.state.health))]
      if !results.isEmpty then
        exportStatus := some (String.intercalate "  ·  " results)
    let recipes := if scene.inventoryOpen then scene.recipes else #[]
    if scene.inventoryOpen then scene := scene.refocusRecipe recipes
    scene := { scene with splitClock := scene.splitClock.endDraw mouseHeld }
    let camera := cameraFor scene.state
    let terrain := scene.state.terrain
    let waterScene := if wasDead && !scene.state.health.dead then
        OriginalSceneWaterStyle.State.teleported scene.waterScene.bg.bgStyle
      else scene.waterScene
    let forceFindWaterfalls := waterScene.bg.instantBGTransitionCounter == 10
    let position := scene.state.player.body.position
    let waterScene := OriginalDesktopLiquid.updateSceneWater waterScene camera.viewport terrain
      (position.x, position.y) scene.tick skyblockLowTiles
    let time := (scene.tick % 216000).toFloat
    let light := fun x y => lightAt terrain x y false
    let liquidRenderer ← scene.liquidRenderer.prepareTargets camera.viewport terrain light waterScene.waterStyle time
    let (waterfallRenderer, waterfalls) := scene.waterfallRenderer.prepare camera.viewport terrain
      scene.state.liquids light liquidRenderer.alpha forceFindWaterfalls focused
    scene := { scene with liquidRenderer, waterScene, waterfallRenderer }
    let sky := skyFrame scene camera
    let localize := (residentResources.map fun r => scene.localize r playerName).getD (fun _ => none)
    let residentPanel := residentResources.bind fun resources =>
      scene.residentPanel resources.fonts localize keys mouseX mouseY
    draw scene patch camera exportStatus mouseX mouseY recipes waterfalls time sky residentPanel localize
    if residentResources.isSome then
      let tileInteraction := unlocked || oldStorage != scene.state.openStorage || oldSign != scene.openSign
      scene ← scene.advanceTalk residentPanel localize keys mouseX mouseY
        (renameActive || editingSign || pointerInSign || scene.inventoryUnderMouse mouseX mouseY) tileInteraction
    scene := { scene with skyAtmosphere := sky.lighting.atmosphere }

private structure Options where
  frames : Option System.FilePath := none
  exportWorld : Option System.FilePath := none
  player : Option System.FilePath := none
  exportPlayer : Option System.FilePath := none
  greenSlime : Option (Nat × Nat) := none

private def run (world : System.FilePath) (options : Options) : IO UInt32 := do
  let bytes ← IO.FS.readBinFile world
  let archive ← IO.ofExcept ((OriginalWorld.decodeArchive bytes).mapError IO.userError)
  let chests ← IO.ofExcept (archive.readChests.mapError IO.userError)
  let signs ← IO.ofExcept (archive.readSigns.mapError IO.userError)
  let terrain := archive.terrain
  let player : Option OriginalPlayerFile.Archive ← options.player.mapM OriginalPlayerFile.read
  let localTime ← Std.Time.PlainDateTime.now
  let ticks := localTime.toWallTime.toNanoseconds.val / 100 + 621355968000000000
  let loaderRandom := UnifiedRandom.seed ticks
  let state ← if options.greenSlime.isSome then
      IO.ofExcept ((OriginalSession.startWithLiquids terrain loaderRandom).mapError IO.userError)
    else do
      let guidHash ← windHash
      IO.ofExcept ((OriginalSession.startArchive archive loaderRandom (some guidHash)).mapError IO.userError)
  let now ← OriginalPlayerFile.savedTimeNow
  let patch : Option FramePatch ← options.frames.mapM fun path => FramePatch.read path terrain (allowTerrainEdits := true)
  let initial : OriginalSession.State := { state with
    health := (player.map (·.enterWorld now)).getD state.health
    inventory := (player.map (·.inventory)).getD state.inventory
    coinAndAmmo := (player.map (·.coinAndAmmo)).getD state.coinAndAmmo
    banks := (player.map (·.banks)).getD state.banks
    unlockedBiomeTorches := player.any (·.unlockedBiomeTorches)
    ateArtisanBread := player.any (·.ateArtisanBread)
    wallFrames := (patch.map (·.wallFrames state.terrain)).getD {}
    mouseItem := player.bind (·.mouseItem), chests, signs }
  let initial ← match options.greenSlime with
    | none => pure initial
    | some (x, y) =>
      if x == 0 || y == 0 || x + 1 ≥ terrain.header.width || y + 1 ≥ terrain.header.height then
        throw (IO.userError "Green Slime spawn must be inside the world.")
      pure (initial.addGreenSlime (16 * x + 8) (16 * y))
  let exportWorld := options.exportWorld.map fun path => (archive, path)
  let title := s!"Lean4Terria — {terrain.header.name}" ++
    ((player.map fun character => s!" — {character.name}").getD "")
  openWindow screenWidth.toUInt32 screenHeight.toUInt32 title
  try
    let templates := (parseDeathTemplates (← originalDeathTemplates)).toOption.getD #[]
    let residentResources ← try
        some <$> ResidentResources.load
      catch e =>
        IO.eprintln s!"Resident dialogue unavailable. {e}"
        pure none
    let initial : OriginalSession.State := { initial with
      contactDeathDust := 100
      contactDeathText := { playerName := (player.map OriginalPlayerFile.Archive.name).getD "Player", templates } }
    runLoop initial patch exportWorld player options.exportPlayer residentResources
  finally closeWindow
  return 0

def usage : String :=
  "Lean4Terria --original-world FILE [--frames JSON] [--green-slime X,Y] [--export-world FILE] [--player FILE.plr [--export-player FILE.plr]]"

private def parseOptions : List String → Options → Except String Options
  | [], options =>
    if options.exportPlayer.isSome && options.player.isNone then
      .error "--export-player requires --player."
    else .ok options
  | "--green-slime" :: value :: rest, options => do
    if options.greenSlime.isSome then throw "Repeated option --green-slime."
    let [rawX, rawY] := value.splitOn "," | throw "Expected --green-slime X,Y in tile coordinates."
    let some x := rawX.toNat? | throw "Invalid X coordinate for --green-slime."
    let some y := rawY.toNat? | throw "Invalid Y coordinate for --green-slime."
    parseOptions rest { options with greenSlime := some (x, y) }
  | flag :: value :: rest, options => do
    if value.isEmpty || value.startsWith "--" then throw s!"Missing file after {flag}."
    let path := some (System.FilePath.mk value)
    let (previous, next) : Option System.FilePath × Options ← match flag with
      | "--frames" => pure (options.frames, { options with frames := path })
      | "--export-world" => pure (options.exportWorld, { options with exportWorld := path })
      | "--player" => pure (options.player, { options with player := path })
      | "--export-player" => pure (options.exportPlayer, { options with exportPlayer := path })
      | _ => throw s!"Unknown option {flag}."
    if previous.isSome then throw s!"Repeated option {flag}."
    parseOptions rest next
  | [flag], _ => .error s!"Missing file after {flag}."

def runArgs (args : List String) : IO UInt32 := do
  if let world :: rest := args then
    if !world.isEmpty && !world.startsWith "--" then
      match parseOptions rest {} with
      | .ok options => return ← run (System.FilePath.mk world) options
      | .error message => IO.eprintln message
  IO.eprintln usage
  return 2

end Lean4Terria.SkeletronVictoryProbe

def main (args : List String) : IO UInt32 := Lean4Terria.SkeletronVictoryProbe.runArgs args
