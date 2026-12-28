import Std.Data.HashMap
import Lean4Terria.OriginalForestChatLayout

/-!
# The Guide's crafting grid (Terraria 1.4.5.8 desktop, `Player.Settings.CraftingGridControl = 0`): layout, draws, input

The default crafting window the Guide's Crafting button opens (`Main.NPCChatText_GuideReverseCrafting` →
`NewCraftingUI.Open`), as one frame of the client runs it: `NewCraftingUI.UpdateUI` (the update pass:
`UserInterface.Update` — hover, the left button, the wheel — then `UIElement.Update` of the tree) and
`NewCraftingUI.DrawUI` (`Draw` → `UpdateCraftAreaSize`, `UpdateText`, `UpdateContents`, the element tree, then
`NewCraftingUI.DrawChildren`'s guide slot, texts, selected recipe and grid toggle). Pure: the caller passes the
frame's input and the previous `State`, and gets every `SpriteBatch.Draw` in order (UI space, as FNA's `PushSprite`
stores it) with the state and outputs the frame leaves. Checked draw for draw against the vanilla assembly run in a
private host (`.lake/original-forest-guide-grid/1.4.5.8`).

IL read (desktop `Terraria.exe`): `NewCraftingUI` (`.ctor`, `BuildInfinitesMenuContents`, `Open`, `OnActivate`,
`Draw`, `UpdateCraftAreaSize`, `UpdateText`, `UpdateContents`, `ResetRecipes`, `FitsFilter`, `DrawChildren`,
`DrawRecipeSlot`, `HandleCraftSlot`, `get_SelectedEntry`), `NewCraftingUI.ItemGrid.DrawSlot`,
`UIDynamicItemCollection<T>` (`DrawSelf`, `GetGridParameters`, `GetItemSlotHitbox`, `UpdateSize`, `Recalculate`,
`Update`), `UIElement` (`.ctor`, `Recalculate`, `GetDimensionsBasedOnParentDimensions`, `RecalculateChildren`, `Draw`,
`DrawChildren`, `GetElementAt`, `ContainsPoint`, `GetClippingRectangle`, `MouseOver` / `MouseOut` / `LeftClick` /
`ScrollWheel` bubbling), `UserInterface` (`Update`, `HandleClick`, `Draw`, `SetState`, `ResetState`, `GetDimensions`),
`UIList` (+ `UIInnerList`), `UIScrollbar`, `UIPanel`, `UIText`, `UIWrappedSearchBar` / `UISearchBar` / `UITextBox`,
`UIImageButton`, `UIImageFramed`, `UIHorizontalSeparator`, `UICreativeItemsInfiniteFilteringOptions` and the
`ItemFilters.*.GetImage` frames, `ItemSlot.Draw` (contexts 7, 41, 42, 43), `ItemSlot.DrawItemIcon`,
`DrawItem_GetColorAndScale`, `GetItemLight`, `Item.GetAlpha` / `GetColor`, `CraftingUI.DrawGridToggle`,
`Utils.DrawSelectedCraftingBarIndicator`, `Utils.DrawPanel`, FNA `SpriteBatch.Draw` overloads.

## What is an input

* the frame: backbuffer size, `Main.UIScale` (as the setter leaves it), the UI-space mouse, `Main.mouseLeft` /
  `mouseLeftRelease`, `PlayerInput.ScrollWheelDeltaForUI`, the guide item and the identity of the `Main.guideItem`
  object, and `Main.availableRecipe[0 .. numAvailableRecipes)` after `Recipe.UpdateRecipeList` (what the existing
  crafting logic computes);
* the catalogue: per recipe its create item and stack, materials, `Main.GetRecipeRequirementsText(recipe, false)` and
  `AvailableFilters[k].FitsFilter(createItem)` for the 11 tabs; per item its texture size, `Item.color`, `alpha`,
  name, `DrawAnimationVertical` state; the texture sizes of the UI art; the language strings (`LegacyInterface.25`,
  `.24`, `.21`, `UI.PlayerNameSlot`); the `Mouse_Text` / `Item_Stack` fonts (the desktop's runtime XNB fonts).

## What is an output

Every `SpriteBatch.Draw` in order (`Output.sprites`, the `OriginalForestChatLayout.Sprite` record the desktop draw
layer already takes), the scissor rectangle of the grid's draws and the sprite range inside it, the click areas of the
frame (`cells`, `areas`), `mouseInterface`, the hovered item, whether the guide slot's `ItemSlot.Handle` ran (the
existing crafting logic performs the swap) and whether a recipe was clicked; and the next `State` (selection,
`focusRecipe`, scroll, filter tab, recipe entries, hover and button state).

## Boundaries (`Except String`, never a guess)

Items whose icon is not the generic path (`Item.GetAlpha` special types and boss bags, `GetItemLight` specials,
glow masks, item 5644's frame override, an animation other than `DrawAnimationVertical`), the search box taking text or its right-click, the scrollbar being dragged, the grid
toggle being clicked (it closes the grid), gamepad input, a non-air `Main.mouseItem` over the grid's slots
(`ShouldHighlightSlotForMouseItem` / `GetDimSlotForMouseItem`), a `RecipeFilter` (station filter: not used by the
Guide), Journey mode (the creative toggle shifts the grid toggle), and an item texture that is not loaded (the
vanilla grid stops drawing at the first unloaded texture and loads it; here every texture counts as loaded).
-/

namespace Lean4Terria.OriginalForestGuideCraftGridLayout

open OriginalForestChatLayout (Sprite Color Font Rect white black multiplyRGBA)

/-! ## Float32 and colours as the IL computes them -/

private def single (n : Int) : Float32 := (Int32.ofInt n).toFloat32
private def truncI (f : Float32) : Int := f.toInt32.toInt
private def natF (n : Nat) : Float32 := single n

/-- `MathHelper.Clamp(value, min, max)` (FNA: `value > max ? max : value`, then `< min ? min`). -/
private def clampF (v lo hi : Float32) : Float32 :=
  let v := if v > hi then hi else v
  if v < lo then lo else v

/-- `Color * float` (FNA): `(int)(channel * scale)` per channel, clamped. -/
def scaleColor (c : Color) (s : Float32) : Color :=
  Color.mk' (truncI (natF c.r * s)) (truncI (natF c.g * s)) (truncI (natF c.b * s)) (truncI (natF c.a * s))

/-- A colour from its packed value (`R | G << 8 | B << 16 | A << 24`). -/
def Color.ofPacked (v : UInt32) : Color :=
  ⟨(v &&& 0xFF).toNat, ((v >>> 8) &&& 0xFF).toNat, ((v >>> 16) &&& 0xFF).toNat, ((v >>> 24) &&& 0xFF).toNat⟩

def transparent : Color := ⟨0, 0, 0, 0⟩

/-! ### Theme colours

`Utils.ShiftBlueToCyanTheme` (`ShiftHue(c, -0.04, 0.04, 0.2)` through `Main.rgbToHsl` / `hslToRgb`) is only ever
applied to constant colours here; these are its results for those inputs, as vanilla computes them (checked by the
replay on every frame), not a transcription of the HSL code. -/

/-- the main panel: `ShiftBlueToCyanTheme(new Color(63, 82, 151) * 0.7f) * 0.8f` -/
def panelBackground : Color := Color.ofPacked 0x8e6c401a
/-- `ShiftBlueToCyanTheme(Color.Black) * 0.8f` -/
def panelBorder : Color := Color.ofPacked 0xcc070609
/-- the search box: `ShiftBlueToCyanTheme(new Color(35, 40, 83))` (background and border) -/
def searchPanelColor : Color := Color.ofPacked 0xff6f381b
/-- `ShiftBlueToCyanTheme(new Color(89, 116, 213, 255) * 0.9f)` -/
def separatorColor : Color := Color.ofPacked 0xe5da8b49
/-- `ItemSlot.Draw` contexts 41 / 42 / 43: `ShiftBlueToCyanTheme(new Color(16, 36, 56, 180) * 0.9f)` -/
def craftSlotColor : Color := Color.ofPacked 0xa24a3a0a
/-- `NewCraftingUI.DisabledSlotColor` -/
def disabledSlotColor : Color := ⟨160, 160, 160, 255⟩
/-- `Main.OurFavoriteColor` -/
def ourFavoriteColor : Color := ⟨255, 231, 69, 255⟩
/-- `Main.inventoryBack` while the grid draws (the value `ItemSlot.Draw` restores to: `(220, 220, 220, 220)`). -/
def inventoryBackDefault : Color := ⟨220, 220, 220, 220⟩

/-! ## FNA `SpriteBatch.Draw` overloads -/

/-- `Draw(texture, Vector2 position, Color)` -/
def drawAt (tex : String) (tw th : Nat) (x y : Float32) (c : Color) : Sprite :=
  { tex, sourceX := 0, sourceY := 0, sourceW := 1, sourceH := 1, destX := x, destY := y, destW := natF tw,
    destH := natF th, originX := 0, originY := 0, rotSin := 0, rotCos := 1, depth := 0, color := c.packed, effects := 0 }

/-- `Draw(texture, Vector2 position, Rectangle? source, Color)` -/
def drawAtSrc (tex : String) (tw th : Nat) (x y : Float32) (src : Rect) (c : Color) : Sprite :=
  { tex, sourceX := single src.x / natF tw, sourceY := single src.y / natF th, sourceW := single src.w / natF tw,
    sourceH := single src.h / natF th, destX := x, destY := y, destW := single src.w, destH := single src.h,
    originX := 0, originY := 0, rotSin := 0, rotCos := 1, depth := 0, color := c.packed, effects := 0 }

/-- `Draw(texture, Rectangle destination, Color)` -/
def drawRect (tex : String) (d : Rect) (c : Color) : Sprite :=
  { tex, sourceX := 0, sourceY := 0, sourceW := 1, sourceH := 1, destX := single d.x, destY := single d.y,
    destW := single d.w, destH := single d.h, originX := 0, originY := 0, rotSin := 0, rotCos := 1, depth := 0,
    color := c.packed, effects := 0 }

/-- `Draw(texture, Rectangle destination, Rectangle? source, Color)` -/
def drawRectSrc (tex : String) (tw th : Nat) (d src : Rect) (c : Color) : Sprite :=
  { tex, sourceX := single src.x / natF tw, sourceY := single src.y / natF th, sourceW := single src.w / natF tw,
    sourceH := single src.h / natF th, destX := single d.x, destY := single d.y, destW := single d.w,
    destH := single d.h, originX := 0, originY := 0, rotSin := 0, rotCos := 1, depth := 0, color := c.packed,
    effects := 0 }

/-- `Draw(texture, position, source, color, rotation 0, origin, float scale, effects 0, depth 0)` (FNA's scaled
overload, the same arithmetic as `OriginalForestChatLayout.draw`). -/
def drawScaled (tex : String) (tw th : Nat) (x y : Float32) (src : Option Rect) (c : Color) (ox oy sx sy : Float32) :
    Sprite :=
  OriginalForestChatLayout.draw tex tw th x y src c 0 ox oy sx sy

/-! ## Inputs -/

/-- What `ItemSlot.DrawItemIcon` needs of an item type. -/
structure ItemVisual where
  type : Nat
  /-- `TextureAssets.Item[type]` size (`Images/Item_<type>`) -/
  texW : Nat
  texH : Nat
  /-- `Item.color` -/
  color : Color := transparent
  /-- `Item.alpha` -/
  alpha : Nat := 0
  /-- `Item.Name` (the guide line "Showing recipes that use …") -/
  name : String := ""
  /-- `Main.itemAnimations[type]` when it is a `DrawAnimationVertical`: `(FrameCount, Frame, PingPong)` -/
  animation : Option (Nat × Nat × Bool) := none
  /-- Why the generic icon path does not apply (`Item.GetAlpha` special type or boss bag, `GetItemLight` special,
  `glowMask`, another kind of `Main.itemAnimations`): drawing it is a boundary. -/
  special : Option String := none
  deriving Repr, Inhabited

/-- `Item.GetAlpha` special types (`IL_002e` … `IL_0782` dispatch of 1.4.5.8), as ranges. -/
def getAlphaSpecialTypes : List (Nat × Nat) :=
  [(51, 51), (58, 58), (75, 75), (119, 122), (184, 184), (198, 203), (217, 220), (501, 502), (520, 522), (547, 549),
   (575, 575), (671, 671), (757, 757), (787, 787), (1260, 1260), (1306, 1306), (1326, 1326), (1332, 1332),
   (1446, 1446), (1506, 1508), (1543, 1545), (1572, 1572), (1734, 1735), (1826, 1826), (1867, 1868), (2763, 2765),
   (2782, 2786), (3065, 3065), (3191, 3191), (3453, 3459), (3522, 3522), (3580, 3580), (3764, 3769), (3822, 3822),
   (3858, 3858), (4143, 4143), (4258, 4259), (4354, 4354), (4377, 4378), (4389, 4389), (4956, 4956), (4988, 4988),
   (5043, 5043), (5127, 5128), (5335, 5335), (5535, 5536), (5669, 5671), (6155, 6155), (6173, 6173)]

/-- `ItemSlot.GetItemLight` special types (Disco colour, 5128). -/
def itemLightSpecialTypes : List Nat := [662, 663, 5444, 5450, 5643, 5128]

/-- `ItemSlot.DrawItemIcon` overrides the animation frame of type 5644 (outside context 31). -/
def iconFrameSpecialTypes : List Nat := [5644]

/-- One recipe as the grid shows it. -/
structure Recipe where
  /-- `Main.recipe` index -/
  index : Nat
  create : Nat
  createStack : Nat
  /-- `requiredItem[0 ..]` up to the first air: `(type, stack)` -/
  materials : Array (Nat × Nat)
  /-- `Main.GetRecipeRequirementsText(recipe, false)` -/
  requirements : String
  /-- `_filterer.AvailableFilters[k].FitsFilter(createItem)`, k = 0 … 10 (tab order) -/
  fits : Array Bool
  deriving Repr, Inhabited

/-- Everything the frame reads that does not change while the window is open. -/
structure Catalog where
  recipes : Std.HashMap Nat Recipe
  items : Std.HashMap Nat ItemVisual
  /-- texture sizes of the UI art (`Images/...`), from the XNB headers -/
  textures : Std.HashMap String (Nat × Nat)
  mouseText : Font
  itemStack : Font
  /-- `Lang.inter[25]` (the title), `Lang.inter[24]` (empty guide slot), `Lang.inter[21]` ("Showing recipes that
  use"), `Language.GetText("UI.PlayerNameSlot")` (the search box's empty text) -/
  title : String
  guideEmpty : String
  guideShowing : String
  searchHint : String

def Catalog.tex (c : Catalog) (name : String) : Except String (Nat × Nat) :=
  match c.textures[name]? with
  | some s => .ok s
  | none => .error s!"texture size of {name} not supplied"

def Catalog.item (c : Catalog) (t : Nat) : Except String ItemVisual :=
  match c.items[t]? with
  | some v => .ok v
  | none => .error s!"item {t} not in the catalogue"

def Catalog.recipe (c : Catalog) (i : Nat) : Except String Recipe :=
  match c.recipes[i]? with
  | some r => .ok r
  | none => .error s!"recipe {i} not in the catalogue"

/-- One frame's input. -/
structure Input where
  /-- `PlayerInput.OriginalScreenSize` (the backbuffer) -/
  screenWidth : Int
  screenHeight : Int
  /-- `Main.UIScale` as its setter leaves it (`_uiScaleUsed`) -/
  uiScale : Float32 := 1
  /-- `Main.mouseX` / `mouseY` after `PlayerInput.SetZoom_UI` (UI space) -/
  mouseX : Int
  mouseY : Int
  mouseLeft : Bool := false
  mouseLeftRelease : Bool := true
  /-- `PlayerInput.ScrollWheelDeltaForUI` -/
  wheel : Int := 0
  /-- `GameTime.ElapsedGameTime.TotalMilliseconds` (the client's fixed step: 166667 ticks) -/
  elapsedMs : Float := 16.6667
  /-- `Main.guideItem`: `(type, stack)`, `none` for air -/
  guide : Option (Nat × Nat) := none
  /-- `Main.guideItem` after the guide slot's `ItemSlot.Handle` of this frame (the existing crafting logic swaps it
  with the mouse item between the slot's draw and the guide line's): the line shows this one -/
  guideAfter : Option (Nat × Nat) := none
  /-- the identity of the `Main.guideItem` object (`NewCraftingUI._resetForGuideItem` compares references) -/
  guideObject : Int := 0
  /-- `Main.availableRecipe[0 .. numAvailableRecipes)` after `Recipe.UpdateRecipeList` -/
  available : Array Nat := #[]
  /-- `Main.mouseItem` is not air -/
  holdingItem : Bool := false
  deriving Repr, Inhabited

/-! ## The element tree -/

inductive El where
  | state | root | panel | title | search | searchButton | searchPanel | searchBar | textBox | cancel
  | grid | separator | list | innerList | items | scrollbar | filters
  | tab (i : Nat)
  | icon (i : Nat)
  deriving BEq, Hashable, Repr, Inhabited

def filterCount : Nat := 11

def El.children : El → List El
  | .state => [.root]
  | .root => [.panel, .filters]
  | .panel => [.title, .search, .grid]
  | .search => [.searchButton, .searchPanel]
  | .searchPanel => [.searchBar, .cancel]
  | .searchBar => [.textBox]
  | .grid => [.separator, .list, .scrollbar]
  | .list => [.innerList]
  | .innerList => [.items]
  | .filters => (List.range filterCount).map El.tab
  | .tab i => [.icon i]
  | _ => []

def El.parent : El → Option El
  | .state => none
  | .root => some .state
  | .panel | .filters => some .root
  | .title | .search | .grid => some .panel
  | .searchButton | .searchPanel => some .search
  | .searchBar | .cancel => some .searchPanel
  | .textBox => some .searchBar
  | .separator | .list | .scrollbar => some .grid
  | .innerList => some .list
  | .items => some .innerList
  | .tab _ => some .filters
  | .icon i => some (.tab i)

/-- `UIElement.IgnoresMouseInteraction` -/
def El.ignoresMouse : El → Bool
  | .searchBar | .icon _ => true
  | _ => false

/-- `StyleDimension`: `Pixels + Precent * parent`. -/
structure Dim where
  px : Float32 := 0
  pc : Float32 := 0
  deriving Repr, Inhabited

def Dim.get (d : Dim) (parent : Float32) : Float32 := d.px + d.pc * parent

def fill : Dim := ⟨0, 1⟩

structure Style where
  left : Dim := {}
  top : Dim := {}
  width : Dim := {}
  height : Dim := {}
  minW : Dim := {}
  maxW : Dim := fill
  minH : Dim := {}
  maxH : Dim := fill
  hAlign : Float32 := 0
  vAlign : Float32 := 0
  padL : Float32 := 0
  padR : Float32 := 0
  padT : Float32 := 0
  padB : Float32 := 0
  deriving Repr, Inhabited

/-- `CalculatedStyle` -/
structure Calc where
  x : Float32 := 0
  y : Float32 := 0
  w : Float32 := 0
  h : Float32 := 0
  deriving Repr, Inhabited, BEq

/-- `CalculatedStyle.ToRectangle()` -/
def Calc.rect (c : Calc) : Rect := ⟨truncI c.x, truncI c.y, truncI c.w, truncI c.h⟩

structure Dims where
  /-- `_dimensions` (margins are 0 everywhere here, so outer = dimensions) -/
  dims : Calc := {}
  inner : Calc := {}
  deriving Repr, Inhabited

/-- `UIElement.GetDimensionsBasedOnParentDimensions` + the padding step of `Recalculate`. -/
def layout (s : Style) (p : Calc) : Dims :=
  let x := s.left.get p.w + p.x
  let y := s.top.get p.h + p.y
  let w := clampF (s.width.get p.w) (s.minW.get p.w) (s.maxW.get p.w)
  let h := clampF (s.height.get p.h) (s.minH.get p.h) (s.maxH.get p.h)
  let x := x + (p.w * s.hAlign - w * s.hAlign)
  let y := y + (p.h * s.vAlign - h * s.vAlign)
  let d : Calc := ⟨x, y, w, h⟩
  { dims := d, inner := ⟨x + s.padL, y + s.padT, w - (s.padL + s.padR), h - (s.padT + s.padB)⟩ }

/-! ## State -/

/-- One `NewCraftingUI.RecipeEntry`. -/
structure Entry where
  index : Nat
  availableIndex : Int := -1
  gridIndex : Nat := 0
  deriving Repr, Inhabited, BEq

/-- `UserInterface.InputPointerCache` (left button). -/
structure Pointer where
  wasDown : Bool := false
  lastDown : Option El := none
  lastClicked : Option El := none
  lastTimeDown : Float := 0
  deriving Repr, Inhabited

structure State where
  dims : Std.HashMap El Dims := {}
  /-- `_gridContainer.Height.Pixels` (0 until the first `UpdateCraftAreaSize`) -/
  gridHeightPx : Float32 := 0
  /-- `_text` (`UIText`) contents and its layout size -/
  titleText : String := ""
  titleW : Float32 := 0
  titleH : Float32 := 0
  /-- `_searchBar.Width.Pixels` -/
  searchWidthPx : Float32 := 0
  /-- the search box `UITextBox` MinWidth / MinHeight (`UITextPanel.SetText` of the empty text) -/
  textBoxMinW : Float32 := 0
  textBoxMinH : Float32 := 0
  /-- the item grid: `MinHeight.Pixels`, `_itemsPerLine`, `_contents` (entry positions in `recipes`) -/
  itemsMinH : Float32 := 0
  perLine : Nat := 0
  contents : Array Nat := #[]
  innerListTop : Float32 := 0
  innerListHeight : Float32 := 0
  /-- `UIScrollbar` -/
  viewPosition : Float32 := 0
  viewSize : Float32 := 1
  maxViewSize : Float32 := 20
  hoveringHandle : Bool := false
  /-- `UserInterface` -/
  lastHover : Option El := none
  left : Pointer := {}
  clickDisabledMs : Float := 0
  totalMs : Float := 0
  /-- `_filterer.ActiveFilters` (the tab index) -/
  activeFilter : Option Nat := none
  /-- `_recipes` (insertion order), `_filteredRecipes` (positions in `recipes`) -/
  recipes : Array Entry := #[]
  filtered : Array Nat := #[]
  resetForGuide : Option Int := none
  selected : Option Nat := none
  /-- `Main.focusRecipe` -/
  focusRecipe : Int := 0
  deriving Inhabited

/-- What a frame reports besides its draws. -/
structure Output where
  sprites : Array Sprite := #[]
  /-- `player.mouseInterface` set by the window -/
  mouseInterface : Bool := false
  /-- the item `ItemSlot.MouseHover` made `Main.HoverItem` (`none`: not touched) -/
  hoverItem : Option Nat := none
  /-- the guide slot's `ItemSlot.Handle(ref Main.guideItem, 7, true)` ran (hovered: the crafting logic swaps) -/
  guideSlotHandle : Bool := false
  /-- `Main.stackSplit = 15` and `_preventCraftingBecauseClickWasUsedToChangeFocusedRecipe` (a recipe was clicked) -/
  recipeClicked : Bool := false
  /-- `UIList.GetClippingRectangle` (backbuffer pixels): the scissor of the grid's draws -/
  clip : Rect := ⟨0, 0, 0, 0⟩
  /-- sprite index range drawn inside that scissor -/
  clipRange : Nat × Nat := (0, 0)
  /-- the click areas of this frame (UI space): the drawn grid cells `(recipe index, hitbox)` (the hover test also
  requires the item grid itself to be hovered, i.e. the point inside the list), and the named areas: `guide`, `create`,
  `material i`, `tab i`, `search`, `cancel`, `toggle` (the toggle's test is the open square 29 x 29 around it),
  `scrollbar`, `window` -/
  cells : Array (Nat × Rect) := #[]
  areas : Array (String × Rect) := #[]
  deriving Inhabited

/-! ## Styles -/

def textBoxPad : Float32 := 12

def State.style (st : State) (cat : Catalog) (e : El) : Except String Style := do
  match e with
  | .state => return { left := ⟨20, 0⟩, top := ⟨312, 0⟩, width := ⟨490, 0⟩, height := ⟨-350, 1⟩ }
  | .root => return { width := fill, height := fill }
  | .panel => return { width := fill, height := ⟨-38, 1⟩, top := ⟨38, 0⟩, padL := 12, padR := 8, padT := 12, padB := 12 }
  | .title =>
    return { left := ⟨-1, 0⟩, top := ⟨-2, 0⟩, minW := ⟨st.titleW, 0⟩, minH := ⟨st.titleH, 0⟩ }
  | .search => return { height := ⟨24, 0⟩, width := ⟨st.searchWidthPx, 1⟩, top := ⟨-4, 0⟩, hAlign := 1 }
  | .searchButton =>
    let (w, h) ← cat.tex "Images/UI/Bestiary/Button_Search_2"
    return { width := ⟨natF w, 0⟩, height := ⟨natF h, 0⟩, vAlign := 0.5 }
  | .searchPanel =>
    let (w, _) ← cat.tex "Images/UI/Bestiary/Button_Search_2"
    return { width := ⟨-(natF w) - 3, 1⟩, height := fill, vAlign := 0.5, hAlign := 1 }
  | .searchBar => return { width := fill, height := fill, vAlign := 0.5 }
  | .textBox =>
    return { width := fill, height := fill, vAlign := 0.5, minW := ⟨st.textBoxMinW, 0⟩, minH := ⟨st.textBoxMinH, 0⟩,
             padL := textBoxPad, padR := textBoxPad, padT := textBoxPad, padB := textBoxPad }
  | .cancel =>
    let (w, h) ← cat.tex "Images/UI/SearchCancel"
    return { width := ⟨natF w, 0⟩, height := ⟨natF h, 0⟩, hAlign := 1, vAlign := 0.5, left := ⟨-2, 0⟩ }
  | .grid => return { width := fill, height := ⟨st.gridHeightPx, 1⟩, vAlign := 1 }
  | .separator =>
    let (_, h) ← cat.tex "Images/UI/CharCreation/Separator1"
    return { width := ⟨-8, 1⟩, height := ⟨natF h, 0⟩, hAlign := 0.5 }
  | .list => return { width := ⟨-20, 1⟩, height := ⟨-7, 1⟩, vAlign := 1 }
  | .innerList => return { width := fill, height := fill, top := ⟨st.innerListTop, 0⟩ }
  | .items => return { width := fill, hAlign := 0.5, minH := ⟨st.itemsMinH, 0⟩ }
  | .scrollbar => return { width := ⟨20, 0⟩, maxW := ⟨20, 0⟩, height := ⟨-19, 1⟩, top := ⟨-4, 0⟩, vAlign := 1, hAlign := 1, padT := 5, padB := 5 }
  | .filters => return { height := ⟨40, 0⟩, width := ⟨natF (40 * filterCount), 0⟩, top := ⟨4, 0⟩, hAlign := 0.5 }
  | .tab i => return { left := ⟨natF (40 * i), 0⟩, width := ⟨40, 0⟩, height := ⟨46, 0⟩ }
  | .icon _ => return { left := ⟨6, 0⟩, width := ⟨28, 0⟩, height := ⟨30, 0⟩, vAlign := 0.5 }

/-- `UserInterface.GetDimensions()`: `(0, 0, OriginalScreenSize / UIScale)`. -/
def screenCalc (inp : Input) : Calc := ⟨0, 0, single inp.screenWidth / inp.uiScale, single inp.screenHeight / inp.uiScale⟩

def floatMax : Float32 := Float32.ofBits 0x7F7FFFFF

/-- `UIDynamicItemCollection.UpdateSize`: `_itemsPerLine = width / 44`, `MinHeight = 44 * ceil(count / perLine)`. -/
def State.updateSize (st : State) : State :=
  let w := truncI (st.dims.getD .items {}).dims.w
  let per := (w / 44).toNat
  let rows : Nat := if per == 0 then 0 else
    (Float.ceil (natF st.contents.size / natF per).toFloat).toUInt64.toNat
  { st with perLine := per, itemsMinH := natF (44 * rows) }

/-- `UIScrollbar.SetView(viewSize, maxViewSize)` -/
def State.setView (st : State) (viewSize maxViewSize : Float32) : State :=
  let viewSize := clampF viewSize 0 maxViewSize
  { st with viewPosition := clampF st.viewPosition 0 (maxViewSize - viewSize), viewSize, maxViewSize }

/-- `UIElement.Recalculate` of `e` and its subtree (the item grid's `UpdateSize` after its own recalculation;
`UIList.Recalculate`'s inner height and `UpdateScrollbar`). -/
partial def State.recalc (st : State) (cat : Catalog) (inp : Input) (e : El) : Except String State := do
  let parentInner : Calc := match e.parent with
    | none => screenCalc inp
    | some p => (st.dims.getD p {}).inner
  -- `Recalculate`: a child of a UIList sees an unbounded parent height
  let parentInner := if e.parent == some .list then { parentInner with h := floatMax } else parentInner
  let d := layout (← st.style cat e) parentInner
  let mut st := { st with dims := st.dims.insert e d }
  for c in e.children do st ← st.recalc cat inp c
  if e == .items then st := st.updateSize
  if e == .list then
    let ih := (st.dims.getD .items {}).dims.h
    st := { st with innerListHeight := ih }
    st := st.setView (st.dims.getD .list {}).inner.h ih
  return st

/-! ## Hit testing and hover (`UIElement.GetElementAt`, `ContainsPoint`, `MouseOver` / `MouseOut` bubbling) -/

/-- `ContainsPoint`: the `_dimensions` rectangle (`UIInnerList` contains every point). -/
def State.contains (st : State) (e : El) (mx my : Int) : Bool :=
  if e == .innerList then true else (st.dims.getD e {}).dims.rect.contains mx my

/-- `UIElement.GetElementAt` (no element here passes the mouse through). -/
partial def State.elementAt (st : State) (e : El) (mx my : Int) : Option El := Id.run do
  let mut found : Option El := none
  for c in e.children.reverse do
    if !c.ignoresMouse && st.contains c mx my then
      found := some c
      break
  match found with
  | some c => st.elementAt c mx my
  | none => if e.ignoresMouse then none else if st.contains e mx my then some e else none

partial def El.chain (e : El) : List El := e :: (match e.parent with | some p => p.chain | none => [])

/-- `IsMouseHovering`: `MouseOut` of the last hovered element and `MouseOver` of the new one both bubble to the root,
so after an update exactly the new element and its ancestors are hovering. -/
def State.hovering (st : State) (e : El) : Bool :=
  match st.lastHover with
  | some h => h.chain.contains e
  | none => false

/-! ## The recipe lists (`ResetRecipes`, `UpdateContents`) -/

/-- `NewCraftingUI.ResetRecipes` -/
def State.resetRecipes (st : State) (inp : Input) : State :=
  { st with resetForGuide := some inp.guideObject, recipes := #[], filtered := #[] }

/-- `NewCraftingUI.FitsFilter`: the active tab's `FitsFilter` (the empty search fits everything; no `RecipeFilter`). -/
def fitsFilter (cat : Catalog) (active : Option Nat) (index : Nat) : Except String Bool := do
  match active with
  | none => return true
  | some k => return ((← cat.recipe index).fits[k]?).getD false

/-- `NewCraftingUI.UpdateContents` (after the caller's `Recipe.UpdateRecipeList`). -/
def State.updateContents (st : State) (cat : Catalog) (inp : Input) : Except String State := do
  let mut st := st
  if st.resetForGuide != some inp.guideObject then st := st.resetRecipes inp
  st := { st with recipes := st.recipes.map ({ · with availableIndex := -1 }) }
  let wasEmpty := st.filtered.isEmpty
  for i in [0:inp.available.size] do
    let idx := inp.available[i]!
    match st.recipes.findIdx? (·.index == idx) with
    | some p => st := { st with recipes := st.recipes.modify p ({ · with availableIndex := i }) }
    | none =>
      let mut e : Entry := { index := idx, availableIndex := i }
      if ← fitsFilter cat st.activeFilter idx then
        e := { e with gridIndex := st.filtered.size }
        st := { st with filtered := st.filtered.push st.recipes.size }
      st := { st with recipes := st.recipes.push e }
  match st.selected with
  | none => pure ()
  | some sel =>
    match st.recipes.find? (·.index == sel) with
    | none => st := { st with selected := none }
    | some e => if e.availableIndex >= 0 then st := { st with focusRecipe := e.availableIndex }
  if st.contents.size != st.filtered.size || (wasEmpty && st.filtered.size > 0) then
    st := { st with contents := st.filtered }
    st := st.updateSize
  return st

/-! ## The update pass (`NewCraftingUI.UpdateUI` → `UserInterface.Update`) -/

/-- What the click on an element does (`LeftClick` bubbling to the handlers of this tree). -/
def State.leftClick (st : State) (inp : Input) (e : El) : Except String State := do
  for x in e.chain do
    match x with
    | .tab i =>
      -- singleFilterButtonClick: a tab not active clears the others, then ToggleFilter; OnClickingOption → ResetRecipes
      let active := if st.activeFilter == some i then none else some i
      return { st with activeFilter := active }.resetRecipes inp
    | .searchButton | .searchPanel => throw "the search box was clicked (Click_SearchArea: text input is not transcribed)"
    | .cancel => throw "the search cancel button was clicked (not transcribed)"
    | _ => pure ()
  return st

def State.update (st : State) (cat : Catalog) (inp : Input) : Except String (State × Bool) := do
  let mut st := st
  let hovered := st.elementAt .state inp.mouseX inp.mouseY
  st := { st with clickDisabledMs := max 0 (st.clickDisabledMs - inp.elapsedMs), totalMs := st.totalMs + inp.elapsedMs }
  let disabled := st.clickDisabledMs > 0
  if hovered != st.lastHover then st := { st with lastHover := hovered }
  if !disabled then
    let down := inp.mouseLeft
    let p := st.left
    if down && !p.wasDown && hovered.isSome then
      let t := hovered.get!
      if t.chain.contains .scrollbar then throw "the scrollbar was pressed (dragging is not transcribed)"
      let mut p := { p with lastDown := some t }
      if p.lastClicked == some t && st.totalMs - p.lastTimeDown < 500 then p := { p with lastClicked := none }
      st := { st with left := { p with lastTimeDown := st.totalMs } }
    else if !down && p.wasDown && p.lastDown.isSome then
      let ld := p.lastDown.get!
      if st.contains ld inp.mouseX inp.mouseY then
        st ← st.leftClick inp ld
        st := { st with left := { st.left with lastClicked := some ld } }
      st := { st with left := { st.left with lastDown := none } }
    st := { st with left := { st.left with wasDown := down } }
  if inp.wheel != 0 then
    if let some h := hovered then
      if h.chain.contains .list then
        st := { st with viewPosition := clampF (st.viewPosition - single inp.wheel) 0 (st.maxViewSize - st.viewSize) }
  -- UIElement.Update: the item grid sets mouseInterface while hovered
  return (st, st.hovering .items)

/-! ## Drawing helpers -/

/-- `UIPanel.DrawPanel` (corner 12, bar 4) on `_dimensions`. -/
def drawPanel (tex : String) (tw th : Nat) (d : Calc) (c : Color) : Array Sprite :=
  let cs : Int := 12
  let bs : Int := 4
  let x1 := truncI d.x
  let y1 := truncI d.y
  let x2 := x1 + truncI d.w - cs
  let y2 := y1 + truncI d.h - cs
  let w := x2 - x1 - cs
  let h := y2 - y1 - cs
  let r (a b c' d' : Int) : Rect := ⟨a, b, c', d'⟩
  #[drawRectSrc tex tw th (r x1 y1 cs cs) (r 0 0 cs cs) c,
    drawRectSrc tex tw th (r x2 y1 cs cs) (r (cs + bs) 0 cs cs) c,
    drawRectSrc tex tw th (r x1 y2 cs cs) (r 0 (cs + bs) cs cs) c,
    drawRectSrc tex tw th (r x2 y2 cs cs) (r (cs + bs) (cs + bs) cs cs) c,
    drawRectSrc tex tw th (r (x1 + cs) y1 w cs) (r cs 0 bs cs) c,
    drawRectSrc tex tw th (r (x1 + cs) y2 w cs) (r cs (cs + bs) bs cs) c,
    drawRectSrc tex tw th (r x1 (y1 + cs) cs h) (r 0 cs cs bs) c,
    drawRectSrc tex tw th (r x2 (y1 + cs) cs h) (r (cs + bs) cs cs bs) c,
    drawRectSrc tex tw th (r (x1 + cs) (y1 + cs) w h) (r cs cs bs bs) c]

/-- `UIPanel.DrawSelf`: background, then border. -/
def panelSprites (cat : Catalog) (d : Calc) (bg border : Color) : Except String (Array Sprite) := do
  let (bw, bh) ← cat.tex "Images/UI/PanelBackground"
  let (rw, rh) ← cat.tex "Images/UI/PanelBorder"
  return drawPanel "Images/UI/PanelBackground" bw bh d bg ++ drawPanel "Images/UI/PanelBorder" rw rh d border

/-- `ChatManager.DrawColorCodedStringWithShadow(…, text, pos, color, 0, origin, scale, -1, spread)` (plain text). -/
def shadowText (f : Font) (text : String) (x y : Float32) (c : Color) (spread : Float32) (s : Float32 := 1)
    (ox oy : Float32 := 0) : Except String (Array Sprite) :=
  OriginalForestChatLayout.drawWithShadow f text x y c ox oy s s spread

/-- `Item.GetAlpha(color)`, generic branch: `(int)(c * (255 - alpha) / 255f)`, `A = clamp(A - alpha)`. -/
def getAlpha (it : ItemVisual) (c : Color) : Color :=
  let f : Float32 := single (255 - it.alpha : Int) / 255
  Color.mk' (truncI (natF c.r * f)) (truncI (natF c.g * f)) (truncI (natF c.b * f)) ((c.a : Int) - it.alpha)

/-- `Item.GetColor(color)`: `item.color - (255 - c)` per channel, clamped. -/
def getColor (it : ItemVisual) (c : Color) : Color :=
  Color.mk' ((it.color.r : Int) - (255 - c.r)) ((it.color.g : Int) - (255 - c.g)) ((it.color.b : Int) - (255 - c.b))
    ((it.color.a : Int) - (255 - c.a))

/-- Whether the generic icon path applies to an item type. -/
def ItemVisual.check (it : ItemVisual) : Except String Unit := do
  if let some why := it.special then throw s!"item {it.type}: {why}"
  if getAlphaSpecialTypes.any (fun (a, b) => a ≤ it.type && it.type ≤ b) then throw s!"item {it.type}: Item.GetAlpha special type"
  if itemLightSpecialTypes.contains it.type then throw s!"item {it.type}: ItemSlot.GetItemLight special type"
  if iconFrameSpecialTypes.contains it.type then throw s!"item {it.type}: DrawItemIcon frame override"

/-- `ItemSlot.DrawItemIcon(item, context, sb, center, scale, sizeLimit 32, color, dim 1)` (generic path). -/
def itemIcon (it : ItemVisual) (cx cy : Float32) (scale : Float32) (c : Color) : Except String (Array Sprite) := do
  it.check
  let tex := s!"Images/Item_{it.type}"
  -- Utils.Frame(texture) or DrawAnimationVertical.GetFrame(texture, -1): Frame(1, FrameCount, 0, frame), height - 2
  let frame : Rect := match it.animation with
    | none => ⟨0, 0, it.texW, it.texH⟩
    | some (n, f, pp) =>
      let f := if pp && f ≥ n then n * 2 - 2 - f else f
      let h := it.texH / n
      ⟨0, f * h, it.texW, (h : Int) - 2⟩
  -- DrawItem_GetColorAndScale: fit into 32 px (width test first when width > height)
  let fit : Float32 :=
    if single frame.w > 32 || single frame.h > 32 then
      if frame.w > frame.h then 32 / single frame.w else 32 / single frame.h
    else 1
  let s := scale * fit * 1
  let ox := single frame.w / 2
  let oy := single frame.h / 2
  let a := scaleColor (multiplyRGBA (getAlpha it c) white) 1
  let mut out := #[drawScaled tex it.texW it.texH cx cy (some frame) a ox oy s s]
  if it.color != transparent then
    out := out.push (drawScaled tex it.texW it.texH cx cy (some frame) (scaleColor (multiplyRGBA (getColor it c) white) 1) ox oy s s)
  return out

/-- `ItemSlot.Draw(sb, ref item, context, position, slotColor)` for contexts 7 (guide), 41 (grid), 42 (create),
43 (material), plain items (not favourite, not new, no mouse item over the slot). -/
def itemSlot (cat : Catalog) (ctx : Nat) (item : Option (Nat × Nat)) (x y : Float32) (slotColor : Color)
    (scale : Float32) (inventoryBack : Color) (gridSelected : Bool) : Except String (Array Sprite) := do
  let (tex, col) := if ctx == 7 then ("Images/Inventory_Back4", inventoryBack) else ("Images/Inventory_Back18", craftSlotColor)
  let col := if ctx == 41 || ctx == 42 || ctx == 43 then multiplyRGBA col slotColor else col
  let col := scaleColor col 1
  let (tw, th) ← cat.tex tex
  let mut out := #[drawScaled tex tw th x y none col 0 0 scale scale]
  if ctx == 41 && gridSelected then
    let (sw, sh) ← cat.tex "Images/Inventory_Back24"
    out := out.push (drawScaled "Images/Inventory_Back24" sw sh x y none inventoryBack 0 0 scale scale)
  let cx := x + natF tw / 2 * scale
  let cy := y + natF th / 2 * scale
  match item with
  | none =>
    if ctx == 7 then
      -- the empty guide slot's hint icon: TextureAssets.Extra[54] frame 18 of 3 x 7, shrunk by 2
      let (ew, eh) ← cat.tex "Images/Extra_54"
      let fw := ew / 3
      let fh := eh / 7
      let fr : Rect := ⟨(18 % 3) * fw, (18 / 3) * fh, fw - 2, fh - 2⟩
      out := out.push (drawScaled "Images/Extra_54" ew eh cx cy (some fr) (scaleColor white (0.35 * 1))
        (single fr.w / 2) (single fr.h / 2) scale scale)
  | some (t, n) =>
    let it ← cat.item t
    out := out ++ (← itemIcon it cx cy scale slotColor)
    if n > 1 then
      let ls := single cat.itemStack.lineSpacing
      let (offX, offY, s) := if ctx == 43 then ((10 : Float32) - 5, single (26 + cat.itemStack.lineSpacing) + 7, scale * 1.2)
        else (10, single (26 + cat.itemStack.lineSpacing), scale)
      out := out ++ (← shadowText cat.itemStack (toString n) (x + offX * scale) (y + offY * scale) (scaleColor slotColor 1) s s 0 ls)
  return out

/-! ## The frame -/

/-- `NewCraftingUI.Open` (from the Guide's Crafting button) → `UserInterface.SetState`: `ResetState` (clicks
disabled for 200 ms, the pointer re-read), `OnActivate` (`_selectedRecipeIndex` = `availableRecipe[focusRecipe]`,
`ResetRecipes`, the search box emptied, no filter), then `Recalculate`. -/
def State.openWindow (cat : Catalog) (inp : Input) (focusRecipe : Int := 0) (availableAtFocus : Nat := 0) : Except String State := do
  let (hw, _) ← cat.mouseText.measure cat.searchHint
  let ptr : Pointer := { wasDown := inp.mouseLeft }
  let st : State := {
    clickDisabledMs := 200
    left := ptr
    focusRecipe := focusRecipe
    selected := some availableAtFocus
    resetForGuide := some inp.guideObject
    titleH := 16
    textBoxMinW := hw * 0.8 + 2 * textBoxPad
    textBoxMinH := 16 * 0.8 + 2 * textBoxPad }
  st.recalc cat inp .state

/-- Grid parameters (`UIDynamicItemCollection.GetGridParameters`): start x / y, first and end index. -/
def State.gridParams (st : State) : Int × Int × Nat × Nat :=
  let r := (st.dims.getD .items {}).dims.rect
  let cull := (st.dims.getD .list {}).dims.rect
  let per : Int := st.perLine
  let centerX := r.x + r.w / 2
  let sx := centerX - truncI (single (44 * per) * 0.5)
  let rows := (min cull.y r.y - cull.y).tdiv 44
  let sy := r.y + (-rows) * 44
  let start := (-rows) * per
  let visible := (Float.ceil (single cull.h / 44).toFloat).toUInt64.toNat * per.toNat
  let stop := min st.contents.size (visible + start.toNat + per.toNat)
  (sx, sy, start.toNat, stop)

/-- `Collision.CheckAABBvAABBCollision` -/
def aabb (a b : Calc) : Bool := a.x < b.x + b.w && a.y < b.y + b.h && b.x < a.x + a.w && b.y < a.y + a.h

structure DrawCtx where
  out : Output := {}
  st : State
  hoveredEntry : Option Nat := none

/-- One frame: the update pass, then the draw pass. `inventoryScale` / `inventoryBack`: `Main.inventoryScale`
(0.85, what `DrawInventory` leaves) and `Main.inventoryBack` when `DrawUI` runs. -/
def frame (cat : Catalog) (st : State) (inp : Input) (inventoryScale : Float32 := 0.85)
    (inventoryBack : Color := inventoryBackDefault) : Except String (State × Output) := do
  let (st, itemsHover) ← st.update cat inp
  let mut st := st
  let mut out : Output := { mouseInterface := itemsHover }
  -- Draw: the window hovered → mouseInterface
  if st.hovering .state then out := { out with mouseInterface := true }
  -- UpdateCraftAreaSize (InGuideCraftMenu: 130)
  if st.gridHeightPx != -130 then
    st := { st with gridHeightPx := -130 }
    st ← st.recalc cat inp .grid
  -- UpdateText
  if cat.title != st.titleText then
    let (tw, _) ← cat.mouseText.measure cat.title
    st := { st with titleText := cat.title, titleW := tw, titleH := 16 }
    st ← st.recalc cat inp .title
    st := { st with searchWidthPx := -((st.dims.getD .title {}).dims.w) - 10 }
    st ← st.recalc cat inp .search
  st ← st.updateContents cat inp
  let mut sp : Array Sprite := #[]
  let d (e : El) := st.dims.getD e {}
  -- the main panel
  sp := sp ++ (← panelSprites cat (d .panel).dims panelBackground panelBorder)
  -- the title (UIText.DrawSelf)
  let ti := (d .title).inner
  sp := sp ++ (← shadowText cat.mouseText cat.title (ti.x + (ti.w - st.titleW) * 0.5) (ti.y - 2 * 1 + (ti.h - 16) * 0) white 1.5)
  -- the search box
  let (bw, bh) ← cat.tex "Images/UI/Bestiary/Button_Search_2"
  let sb := (d .searchButton).dims
  sp := sp.push (drawAt "Images/UI/Bestiary/Button_Search_2" bw bh sb.x sb.y white)
  if st.hovering .searchButton then
    let (ow, oh) ← cat.tex "Images/UI/Bestiary/Button_Search_Border"
    sp := sp.push (drawAt "Images/UI/Bestiary/Button_Search_Border" ow oh sb.x sb.y white)
  sp := sp ++ (← panelSprites cat (d .searchPanel).dims searchPanelColor searchPanelColor)
  sp := sp ++ (← panelSprites cat (d .textBox).dims transparent transparent)
  let tb := (d .textBox).inner
  -- UISearchBar shows its empty text in Color.Gray (Utils.DrawBorderString: shadow spread 1.5, scale 0.8)
  sp := sp ++ (← shadowText cat.mouseText cat.searchHint tb.x (tb.y - 2 * 0.8) ⟨128, 128, 128, 255⟩ 1.5 0.8)
  let (cw, ch) ← cat.tex "Images/UI/SearchCancel"
  let cb := (d .cancel).dims
  sp := sp.push (drawAt "Images/UI/SearchCancel" cw ch cb.x cb.y (scaleColor white (if st.hovering .cancel then 1 else 0.4)))
  -- the separator (Utils.DrawPanel, edge 0)
  let (pw, ph) ← cat.tex "Images/UI/CharCreation/Separator1"
  let se := (d .separator).dims
  let px := Float32.floor se.x
  let py := Float32.floor se.y
  sp := sp.push (drawAtSrc "Images/UI/CharCreation/Separator1" pw ph px py ⟨0, 0, 0, ph⟩ separatorColor)
  sp := sp.push (drawScaled "Images/UI/CharCreation/Separator1" pw ph px py (some ⟨0, 0, pw, ph⟩) separatorColor 0 0
    (se.w / natF pw) 1)
  sp := sp.push (drawAtSrc "Images/UI/CharCreation/Separator1" pw ph (px + se.w) py ⟨pw, 0, 0, ph⟩ separatorColor)
  -- the list: UIList.DrawSelf (inner list Top = -view, Recalculate), then the scissored children
  st := { st with innerListTop := -st.viewPosition }
  st ← st.recalc cat inp .list
  let clipStart := sp.size
  let mut hoveredEntry : Option Nat := none
  let dl := st.dims.getD .list {}
  let di := st.dims.getD .items {}
  -- Main.inventoryScale: the grid's DrawSelf (when the inner list draws it) sets 0.8461538 and leaves it
  let mut curScale := inventoryScale
  if aabb dl.dims di.dims then
    let gridScale : Float32 := 0.8461538553237915
    curScale := gridScale
    let (sx, sy, a, b) := st.gridParams
    for i in [a:b] do
      let pos := st.contents[i]!
      let e := st.recipes[pos]!
      let k : Int := i - a
      let per : Int := st.perLine
      let hx := sx + (k % per) * 44
      let hy := sy + (k / per) * 44
      let hov := st.hovering .items && (Rect.mk hx hy 44 44).contains inp.mouseX inp.mouseY
      out := { out with cells := out.cells.push (e.index, ⟨hx, hy, 44, 44⟩) }
      let selectedHere := st.selected == some e.index
      let r ← cat.recipe e.index
      let avail := e.availableIndex >= 0
      if hov then
        hoveredEntry := some pos
        -- HandleCraftSlot(entry, 41)
        let flag := st.selected != some e.index
        if !avail || flag then
          if flag && inp.mouseLeft && inp.mouseLeftRelease then
            st := { st with selected := some e.index }
            if avail then st := { st with focusRecipe := e.availableIndex }
            out := { out with recipeClicked := true }
          out := { out with hoverItem := some r.create }
        else
          if inp.mouseLeft && inp.mouseLeftRelease then throw "click on the selected available recipe (HoverOverCraftingItemButton) is not transcribed"
          out := { out with hoverItem := some r.create }
      if inp.holdingItem then throw "a mouse item over the recipe slots (ShouldHighlightSlotForMouseItem / GetDimSlotForMouseItem) is not transcribed"
      sp := sp ++ (← itemSlot cat 41 (some (r.create, r.createStack)) (single hx) (single hy)
        (if avail then white else disabledSlotColor) gridScale inventoryBack (st.selected == some e.index))
  let clipEnd := sp.size
  -- the scrollbar (AutoHide: drawn only when it can scroll)
  if st.maxViewSize != st.viewSize then
    let sd := (d .scrollbar)
    let inner := sd.inner
    let (vs, mv) := if st.maxViewSize == 0 && st.viewSize == 0 then ((1 : Float32), (1 : Float32)) else (st.viewSize, st.maxViewSize)
    let handle : Rect := ⟨truncI inner.x, truncI (inner.y + inner.h * (st.viewPosition / mv)) - 3, 20,
      truncI (inner.h * (vs / mv)) + 7⟩
    let hoverHandle := handle.contains inp.mouseX inp.mouseY
    st := { st with hoveringHandle := hoverHandle }
    let bar (tex : String) (r : Rect) (c : Color) : Except String (Array Sprite) := do
      let (tw, th) ← cat.tex tex
      return #[drawRectSrc tex tw th ⟨r.x, r.y - 6, r.w, 6⟩ ⟨0, 0, tw, 6⟩ c,
               drawRectSrc tex tw th ⟨r.x, r.y, r.w, r.h⟩ ⟨0, 6, tw, 4⟩ c,
               drawRectSrc tex tw th ⟨r.x, r.y + r.h, r.w, 6⟩ ⟨0, th - 6, tw, 6⟩ c]
    sp := sp ++ (← bar "Images/UI/Scrollbar2" sd.dims.rect white)
    sp := sp ++ (← bar "Images/UI/ScrollbarInner" handle (scaleColor white (if hoverHandle then 1 else 0.85)))
  -- the filter tabs
  let (fw, fh) ← cat.tex "Images/UI/Creative/Infinite_Tabs_B_2"
  let (iw, ih) ← cat.tex "Images/UI/Creative/Infinite_Icons"
  let iconFrames : Array Nat := #[0, 2, 8, 4, 7, 1, 9, 3, 6, 10, 5]
  for i in [0:filterCount] do
    let active := st.activeFilter == some i
    let fx : Nat := if active then 1 else 0
    let fy : Nat := (if active then 2 else 0) + (if st.hovering (.tab i) then 1 else 0)
    let tdim := (d (.tab i)).dims
    sp := sp.push (drawAtSrc "Images/UI/Creative/Infinite_Tabs_B_2" fw fh tdim.x tdim.y
      ⟨fx * (fw / 2), fy * (fh / 4), fw / 2 - 2, fh / 4 - 2⟩ white)
    let idim := (d (.icon i)).dims
    sp := sp.push (drawAtSrc "Images/UI/Creative/Infinite_Icons" iw ih idim.x idim.y
      ⟨iconFrames[i]! * (iw / 11), 0, iw / 11 - 2, ih⟩ (if active then white else scaleColor white 0.5))
  -- NewCraftingUI.DrawChildren: the guide slot, its line, the shown recipe, the grid toggle
  let base := (d .state).inner.rect
  let ox := single base.x + 24
  let oy := single base.y + 73
  let guideScale := curScale * 1
  let guideBack := scaleColor white 0.7490196228027344
  sp := sp ++ (← itemSlot cat 7 inp.guide ox (oy + 58) white guideScale guideBack false)
  let (bkw, bkh) ← cat.tex "Images/Inventory_Back"
  let guideHit : Rect := ⟨truncI ox, truncI (oy + 58), truncI (natF bkw * 1), truncI (natF bkh * 1)⟩
  out := { out with areas := out.areas.push ("guide", guideHit) }
  if guideHit.contains inp.mouseX inp.mouseY then
    -- ItemSlot.Handle(ref Main.guideItem, 7, true): after the swap, MouseHover shows the slot's item
    out := { out with guideSlotHandle := true, mouseInterface := true }
    if let some (t, _) := inp.guideAfter then out := { out with hoverItem := some t }
  let guideLine ← match inp.guideAfter with
    | none => pure cat.guideEmpty
    | some (t, _) => do pure (cat.guideShowing ++ " " ++ (← cat.item t).name)
  sp := sp ++ (← shadowText cat.mouseText guideLine (ox + 52) (oy + 73) white 1)
  let shown := match hoveredEntry with
    | some p => some st.recipes[p]!
    | none => match st.selected with
      | some sel => st.recipes.find? (·.index == sel)
      | none => none
  if let some e := shown then
    if inp.holdingItem then throw "a mouse item over the recipe slots (ShouldHighlightSlotForMouseItem / GetDimSlotForMouseItem) is not transcribed"
    let r ← cat.recipe e.index
    sp := sp ++ (← shadowText cat.mouseText r.requirements (ox + 52) (oy + 36) white 1)
    let avail := e.availableIndex >= 0
    let cs := curScale * 1
    sp := sp ++ (← itemSlot cat 42 (some (r.create, r.createStack)) ox oy (if avail then white else disabledSlotColor) cs guideBack false)
    let createHit : Rect := ⟨truncI ox, truncI oy, truncI (natF bkw * 1), truncI (natF bkh * 1)⟩
    out := { out with areas := out.areas.push ("create", createHit) }
    if createHit.contains inp.mouseX inp.mouseY then
      -- HandleCraftSlot(entry, 42)
      let flag := st.selected != some e.index
      if (!avail || flag) && flag && inp.mouseLeft && inp.mouseLeftRelease then
        st := { st with selected := some e.index }
        if avail then st := { st with focusRecipe := e.availableIndex }
        out := { out with recipeClicked := true }
      if !avail || flag then out := { out with hoverItem := some r.create }
      else
        if inp.mouseLeft && inp.mouseLeftRelease then throw "click on the selected available recipe (HoverOverCraftingItemButton) is not transcribed"
        out := { out with hoverItem := some r.create }
    let (kw, kh) ← cat.tex "Images/UI/Craft"
    sp := sp.push (drawScaled "Images/UI/Craft" kw kh (ox + 47) (oy + 13) none white 0 0 0.8 0.8)
    let n := r.materials.size
    let s : Float32 := min (11 / natF n) 1
    for i in [0:n] do
      let (t, k) := r.materials[i]!
      let mx := ox + 72 + natF (i * 34) * s
      let my := oy + 22 + (-16) * s
      let ms := curScale * (0.7 * s)
      sp := sp ++ (← itemSlot cat 43 (some (t, k)) mx my white ms guideBack false)
      let hit : Rect := ⟨truncI mx, truncI my, truncI (natF bkw * (0.7 * s)), truncI (natF bkh * (0.7 * s))⟩
      out := { out with areas := out.areas.push (s!"material {i}", hit) }
      if hit.contains inp.mouseX inp.mouseY then out := { out with hoverItem := some t }
  -- CraftingUI.DrawGridToggle(sb, 42, 285, 20030)
  let gx : Int := 42
  let gy : Int := 285
  let toggleHover := inp.mouseX > gx - 15 && inp.mouseX < gx + 15 && inp.mouseY > gy - 15 && inp.mouseY < gy + 15
  let (blw, blh) ← cat.tex "Images/Black_Tile"
  let _ := (blw, blh)
  let mut i : Float32 := 16
  while i > 0 do
    let f := 1 - i / 16
    sp := sp.push (drawRect "Images/Black_Tile" ⟨gx - 16, gy + 16 + truncI i * -1, 32, 2⟩ (scaleColor ourFavoriteColor (f * 0.6)))
    i := i - 1
  sp := sp.push (drawRect "Images/Black_Tile" ⟨gx - 16, gy + 16, 32, 4⟩ ourFavoriteColor)
  let toggleTex := s!"Images/UI/Craft_Toggle_{4 + (if toggleHover then 1 else 0)}"
  let (gw, gh) ← cat.tex toggleTex
  sp := sp.push (drawScaled toggleTex gw gh (single gx) (single gy) none white (natF gw / 2) (natF gh / 2) 1 1)
  if toggleHover then
    out := { out with mouseInterface := true }
    if inp.mouseLeft && inp.mouseLeftRelease then throw "the grid toggle was clicked (it closes the grid)"
  -- the scissor of the grid's draws: UIList.GetClippingRectangle (UI scale matrix, the UI screen, the full scissor)
  let li := dl.inner
  let u := inp.uiScale
  let v0x := li.x * u
  let v0y := li.y * u
  let v1x := (li.x + li.w) * u
  let v1y := (li.y + li.h) * u
  let clampI (v lo hi : Int) : Int := if v < lo then lo else if v > hi then hi else v
  let sw := truncI (single (truncI (single inp.screenWidth / u)) * u)
  let sh := truncI (single (truncI (single inp.screenHeight / u)) * u)
  let rx := clampI (truncI v0x) 0 sw
  let ry := clampI (truncI v0y) 0 sh
  let rw := clampI (truncI (v1x - v0x)) 0 (sw - rx)
  let rh := clampI (truncI (v1y - v0y)) 0 (sh - ry)
  let (bw', bh') := (inp.screenWidth, inp.screenHeight)
  let left := clampI rx 0 bw'
  let top := clampI ry 0 bh'
  let right := clampI (rx + rw) 0 bw'
  let bottom := clampI (ry + rh) 0 bh'
  let named : List (String × El) :=
    (List.range filterCount).map (fun i => (s!"tab {i}", El.tab i)) ++
    [("search", .searchPanel), ("searchButton", .searchButton), ("cancel", .cancel), ("scrollbar", .scrollbar), ("window", .state)]
  out := { out with areas := out.areas ++ (named.map fun (ne : String × El) => (ne.1, (st.dims.getD ne.2 {}).dims.rect)).toArray
                    |>.push ("toggle", ⟨gx - 14, gy - 14, 29, 29⟩) }
  out := { out with sprites := sp, clip := ⟨left, top, right - left, bottom - top⟩, clipRange := (clipStart, clipEnd) }
  return (st, out)

end Lean4Terria.OriginalForestGuideCraftGridLayout
